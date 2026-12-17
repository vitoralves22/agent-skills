"""Validate layered animated asset integrity without external dependencies.

Checks static base cleanliness (residual moving fragments), structural layer
connectivity (detached extremities vs intentional decorative elements), cutout
mask integrity and dynamic clipping, hierarchical joint articulation and raster
joint contact across multiple complete motion cycles, and optionally renders
enlarged diagnostic crops for visual inspection.

Read-only unless --zoom-dir is explicitly provided.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zlib
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PNG_SIG = b"\x89PNG\r\n\x1a\n"


@dataclass
class ImageRGBA:
    width: int
    height: int
    data: bytearray  # RGBA, length == width * height * 4

    def get_rgba(self, x: int, y: int) -> tuple[int, int, int, int]:
        i = (y * self.width + x) * 4
        d = self.data
        return d[i], d[i + 1], d[i + 2], d[i + 3]

    def set_rgba(self, x: int, y: int, r: int, g: int, b: int, a: int) -> None:
        i = (y * self.width + x) * 4
        d = self.data
        d[i] = r
        d[i + 1] = g
        d[i + 2] = b
        d[i + 3] = a

    def alpha(self, x: int, y: int) -> int:
        return self.data[(y * self.width + x) * 4 + 3]

    def copy(self) -> "ImageRGBA":
        return ImageRGBA(self.width, self.height, bytearray(self.data))

    @classmethod
    def blank(cls, width: int, height: int, rgba: tuple[int, int, int, int] = (0, 0, 0, 0)) -> "ImageRGBA":
        return cls(width, height, bytearray(bytes(rgba) * (width * height)))


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(path: Path) -> ImageRGBA:
    """Decode standard 8/16-bit non-interlaced PNG to RGBA using stdlib only."""
    raw = path.read_bytes()
    if not raw.startswith(PNG_SIG):
        return _read_with_pil_fallback(path, "Not a PNG file")

    pos = 8
    ihdr: tuple[int, int, int, int, int, int, int] | None = None
    palette: bytes | None = None
    trns: bytes | None = None
    idat_parts: list[bytes] = []

    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        pos += 8
        chunk = raw[pos : pos + length]
        pos += length + 4  # skip CRC
        if ctype == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            palette = chunk
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat_parts.append(chunk)
        elif ctype == b"IEND":
            break

    if ihdr is None:
        raise ValueError(f"{path}: missing IHDR chunk")
    width, height, bit_depth, color_type, compression, filter_method, interlace = ihdr
    if compression != 0 or filter_method != 0 or interlace != 0 or bit_depth not in (8, 16):
        return _read_with_pil_fallback(
            path, f"Unsupported PNG mode (depth={bit_depth}, interlace={interlace})"
        )

    channels_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in channels_map:
        return _read_with_pil_fallback(path, f"Unsupported PNG color_type={color_type}")
    channels = channels_map[color_type]
    if color_type == 3 and bit_depth != 8:
        return _read_with_pil_fallback(path, f"Unsupported indexed bit_depth={bit_depth}")

    bpp = channels * (bit_depth // 8)
    stride = width * bpp
    decompressed = zlib.decompress(b"".join(idat_parts))
    if len(decompressed) < height * (stride + 1):
        raise ValueError(f"{path}: truncated PNG image data")

    prev = bytearray(stride)
    out = bytearray(width * height * 4)
    src = 0
    step = bit_depth // 8

    for y in range(height):
        ftype = decompressed[src]
        src += 1
        row = bytearray(decompressed[src : src + stride])
        src += stride

        if ftype == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"{path}: unknown PNG filter type {ftype}")

        prev = row
        dst = y * width * 4

        if color_type == 6 and step == 1:
            out[dst : dst + width * 4] = row
        elif color_type == 6:
            for x in range(width):
                p = x * 8
                out[dst] = row[p]
                out[dst + 1] = row[p + 2]
                out[dst + 2] = row[p + 4]
                out[dst + 3] = row[p + 6]
                dst += 4
        elif color_type == 2:
            tr = trns[1] if (trns and len(trns) >= 6) else None
            tg = trns[3] if (trns and len(trns) >= 6) else None
            tb = trns[5] if (trns and len(trns) >= 6) else None
            for x in range(width):
                p = x * 3 * step
                r, g, b = row[p], row[p + step], row[p + 2 * step]
                a = 0 if (tr is not None and r == tr and g == tg and b == tb) else 255
                out[dst] = r
                out[dst + 1] = g
                out[dst + 2] = b
                out[dst + 3] = a
                dst += 4
        elif color_type == 4:
            for x in range(width):
                p = x * 2 * step
                v, a = row[p], row[p + step]
                out[dst] = v
                out[dst + 1] = v
                out[dst + 2] = v
                out[dst + 3] = a
                dst += 4
        elif color_type == 0:
            tgray = trns[1] if (trns and len(trns) >= 2) else None
            for x in range(width):
                v = row[x * step]
                a = 0 if (tgray is not None and v == tgray) else 255
                out[dst] = v
                out[dst + 1] = v
                out[dst + 2] = v
                out[dst + 3] = a
                dst += 4
        elif color_type == 3:
            if palette is None:
                raise ValueError(f"{path}: indexed PNG missing PLTE")
            for x in range(width):
                idx = row[x]
                p = idx * 3
                out[dst] = palette[p]
                out[dst + 1] = palette[p + 1]
                out[dst + 2] = palette[p + 2]
                out[dst + 3] = trns[idx] if (trns and idx < len(trns)) else 255
                dst += 4

    return ImageRGBA(width, height, out)


def _read_with_pil_fallback(path: Path, reason: str) -> ImageRGBA:
    try:
        from PIL import Image  # type: ignore
    except ImportError as exc:
        raise ValueError(f"{path}: {reason} (install Pillow for non-standard/interlaced images)") from exc
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        return ImageRGBA(rgba.width, rgba.height, bytearray(rgba.tobytes()))


def _png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype)
    crc = zlib.crc32(data, crc) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def write_png(path: Path, img: ImageRGBA) -> None:
    """Write RGBA ImageRGBA to an 8-bit PNG using stdlib only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ihdr = struct.pack(">IIBBBBB", img.width, img.height, 8, 6, 0, 0, 0)
    stride = img.width * 4
    rows = bytearray()
    d = img.data
    for y in range(img.height):
        rows.append(0)  # Filter None
        start = y * stride
        rows.extend(d[start : start + stride])
    idat = zlib.compress(bytes(rows), level=6)
    payload = PNG_SIG + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")
    path.write_bytes(payload)


def place_on_canvas(img: ImageRGBA, canvas_w: int, canvas_h: int, offset: tuple[int, int]) -> ImageRGBA:
    """Return a canvas-sized RGBA image with img placed at offset (ox, oy)."""
    ox, oy = offset
    if ox == 0 and oy == 0 and img.width == canvas_w and img.height == canvas_h:
        return img
    out = ImageRGBA.blank(canvas_w, canvas_h)
    src_x0 = max(0, -ox)
    src_y0 = max(0, -oy)
    dst_x0 = max(0, ox)
    dst_y0 = max(0, oy)
    copy_w = min(img.width - src_x0, canvas_w - dst_x0)
    copy_h = min(img.height - src_y0, canvas_h - dst_y0)
    if copy_w <= 0 or copy_h <= 0:
        return out
    for row in range(copy_h):
        si = ((src_y0 + row) * img.width + src_x0) * 4
        di = ((dst_y0 + row) * canvas_w + dst_x0) * 4
        out.data[di : di + copy_w * 4] = img.data[si : si + copy_w * 4]
    return out


def image_to_mask(img: ImageRGBA, threshold: int) -> bytearray:
    """Convert an RGBA image to a 0/1 mask (width*height).

    Uses alpha channel if any pixel is non-opaque; otherwise uses luminance
    (supporting grayscale black/white mask PNGs seamlessly).
    """
    n = img.width * img.height
    d = img.data
    has_transparency = False
    for i in range(3, n * 4, 4):
        if d[i] < 255:
            has_transparency = True
            break
    mask = bytearray(n)
    if has_transparency:
        for idx in range(n):
            if d[idx * 4 + 3] >= threshold:
                mask[idx] = 1
    else:
        for idx in range(n):
            p = idx * 4
            lum = (77 * d[p] + 150 * d[p + 1] + 29 * d[p + 2]) >> 8
            if lum >= threshold:
                mask[idx] = 1
    return mask


def alpha_mask(img: ImageRGBA, threshold: int) -> bytearray:
    n = img.width * img.height
    d = img.data
    mask = bytearray(n)
    for idx in range(n):
        if d[idx * 4 + 3] >= threshold:
            mask[idx] = 1
    return mask


def connected_components(mask: bytearray, width: int, height: int) -> list[dict[str, Any]]:
    """8-connected component labeling on a 0/1 bytearray mask."""
    visited = bytearray(width * height)
    comps: list[dict[str, Any]] = []
    for y in range(height):
        row_off = y * width
        for x in range(width):
            idx = row_off + x
            if not mask[idx] or visited[idx]:
                continue
            visited[idx] = 1
            queue = deque([(x, y)])
            pixels: list[tuple[int, int]] = []
            x0 = x1 = x
            y0 = y1 = y
            sx = sy = 0
            while queue:
                cx, cy = queue.popleft()
                pixels.append((cx, cy))
                sx += cx
                sy += cy
                if cx < x0:
                    x0 = cx
                if cx > x1:
                    x1 = cx
                if cy < y0:
                    y0 = cy
                if cy > y1:
                    y1 = cy
                for ny in range(max(0, cy - 1), min(height, cy + 2)):
                    noff = ny * width
                    for nx in range(max(0, cx - 1), min(width, cx + 2)):
                        nidx = noff + nx
                        if mask[nidx] and not visited[nidx]:
                            visited[nidx] = 1
                            queue.append((nx, ny))
            count = len(pixels)
            comps.append({
                "pixels": pixels,
                "count": count,
                "bbox": [x0, y0, x1 + 1, y1 + 1],
                "centroid": [round(sx / count, 2), round(sy / count, 2)],
            })
    comps.sort(key=lambda c: c["count"], reverse=True)
    return comps


def boundary_pixels(mask: bytearray, width: int, height: int) -> list[tuple[int, int]]:
    """Return opaque pixels touching at least one transparent 4-neighbor or image edge."""
    pts: list[tuple[int, int]] = []
    for y in range(height):
        off = y * width
        for x in range(width):
            idx = off + x
            if not mask[idx]:
                continue
            if (
                x == 0
                or y == 0
                or x == width - 1
                or y == height - 1
                or not mask[idx - 1]
                or not mask[idx + 1]
                or not mask[idx - width]
                or not mask[idx + width]
            ):
                pts.append((x, y))
    return pts


def component_boundary(pixels: list[tuple[int, int]], mask: bytearray, width: int, height: int) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for x, y in pixels:
        idx = y * width + x
        if (
            x == 0
            or y == 0
            or x == width - 1
            or y == height - 1
            or not mask[idx - 1]
            or not mask[idx + 1]
            or not mask[idx - width]
            or not mask[idx + width]
        ):
            out.append((x, y))
    return out or pixels


def min_point_set_distance(pts_a: list[tuple[int, int]], pts_b: list[tuple[int, int]]) -> float:
    if not pts_a or not pts_b:
        return float("inf")
    # Subsample only if huge to stay crisp and fast
    step_a = max(1, len(pts_a) // 400)
    step_b = max(1, len(pts_b) // 400)
    sa = pts_a[::step_a]
    sb = pts_b[::step_b]
    best_sq = float("inf")
    for ax, ay in sa:
        for bx, by in sb:
            dx = ax - bx
            dy = ay - by
            d2 = dx * dx + dy * dy
            if d2 < best_sq:
                best_sq = d2
                if best_sq <= 1:
                    return math.sqrt(best_sq)
    return math.sqrt(best_sq)


def min_dist_point_to_mask(px: float, py: float, mask: bytearray, width: int, height: int, search_r: int) -> float:
    ix, iy = int(round(px)), int(round(py))
    x0 = max(0, ix - search_r)
    x1 = min(width, ix + search_r + 1)
    y0 = max(0, iy - search_r)
    y1 = min(height, iy + search_r + 1)
    best_sq = float("inf")
    for y in range(y0, y1):
        off = y * width
        dy = (y + 0.5) - py
        dy2 = dy * dy
        for x in range(x0, x1):
            if mask[off + x]:
                dx = (x + 0.5) - px
                d2 = dx * dx + dy2
                if d2 < best_sq:
                    best_sq = d2
                    if best_sq <= 0.25:
                        return math.sqrt(best_sq)
    return math.sqrt(best_sq)


def bbox_inside_any(bbox: list[int], regions: list[list[float]]) -> bool:
    x0, y0, x1, y1 = bbox
    for r in regions:
        if x0 >= r[0] and y0 >= r[1] and x1 <= r[2] and y1 <= r[3]:
            return True
    return False


# ---------------------------------------------------------------------------
# 2D affine math & animation timeline evaluation
# ---------------------------------------------------------------------------

Mat2D = tuple[float, float, float, float, float, float]


def mat_identity() -> Mat2D:
    return (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)


def mat_mul(m1: Mat2D, m2: Mat2D) -> Mat2D:
    a1, b1, tx1, c1, d1, ty1 = m1
    a2, b2, tx2, c2, d2, ty2 = m2
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        a1 * tx2 + b1 * ty2 + tx1,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        c1 * tx2 + d1 * ty2 + ty1,
    )


def mat_inv(m: Mat2D) -> Mat2D | None:
    a, b, tx, c, d, ty = m
    det = a * d - b * c
    if abs(det) < 1e-12:
        return None
    inv = 1.0 / det
    ia = d * inv
    ib = -b * inv
    ic = -c * inv
    id_ = a * inv
    itx = -(ia * tx + ib * ty)
    ity = -(ic * tx + id_ * ty)
    return (ia, ib, itx, ic, id_, ity)


def mat_apply(m: Mat2D, x: float, y: float) -> tuple[float, float]:
    a, b, tx, c, d, ty = m
    return a * x + b * y + tx, c * x + d * y + ty


def mat_local(pivot: tuple[float, float], tx: float, ty: float, rotate_deg: float, sx: float, sy: float) -> Mat2D:
    px, py = pivot
    rad = math.radians(rotate_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)
    a = ca * sx
    b = -sa * sy
    c = sa * sx
    d = ca * sy
    ntx = (px + tx) - (a * px + b * py)
    nty = (py + ty) - (c * px + d * py)
    return (a, b, ntx, c, d, nty)


def apply_easing(u: float, name: str) -> float:
    u = max(0.0, min(1.0, u))
    if name == "linear":
        return u
    if name == "ease-in-out":
        return u * u * (3.0 - 2.0 * u)
    if name == "ease-in":
        return u * u * u
    if name == "ease-out":
        inv = 1.0 - u
        return 1.0 - inv * inv * inv
    if name == "step-end":
        return 0.0 if u < 1.0 else 1.0
    raise ValueError(f"Unsupported easing: {name!r}")


def _kf_values(kf: dict[str, Any]) -> dict[str, float]:
    return {
        "tx": float(kf.get("tx", 0.0)),
        "ty": float(kf.get("ty", 0.0)),
        "rotate": float(kf.get("rotate", 0.0)),
        "sx": float(kf.get("sx", 1.0)),
        "sy": float(kf.get("sy", 1.0)),
    }


def eval_motion(motion: dict[str, Any] | None, t: float) -> dict[str, float]:
    rest = {"tx": 0.0, "ty": 0.0, "rotate": 0.0, "sx": 1.0, "sy": 1.0}
    if not motion:
        return rest
    duration = float(motion.get("duration", 0.0))
    keyframes = motion.get("keyframes") or []
    if duration <= 0.0 or not keyframes:
        return rest

    kfs = sorted(keyframes, key=lambda k: float(k["t"]))
    delay = float(motion.get("delay", 0.0))
    direction = motion.get("direction", "normal")
    iterations = motion.get("iterations", "infinite")
    default_easing = motion.get("easing", "linear")

    if t < delay:
        phase = 1.0 if direction in ("reverse", "alternate-reverse") else 0.0
    else:
        elapsed = t - delay
        ended = False
        if iterations != "infinite":
            max_iter = float(iterations)
            total = max_iter * duration
            if elapsed >= total:
                ended = True
                # Exact end of the final iteration
                last_k = max(0, int(math.ceil(max_iter)) - 1)
                frac = max_iter - math.floor(max_iter)
                u = 1.0 if frac == 0.0 else frac
                k = last_k
        if not ended:
            k = int(math.floor(elapsed / duration))
            u = (elapsed - k * duration) / duration
            if u < 0.0:
                u = 0.0
            elif u > 1.0:
                u = 1.0
        if direction == "normal":
            phase = u
        elif direction == "reverse":
            phase = 1.0 - u
        elif direction == "alternate":
            phase = (1.0 - u) if (k % 2 == 1) else u
        elif direction == "alternate-reverse":
            phase = u if (k % 2 == 1) else (1.0 - u)
        else:
            raise ValueError(f"Unsupported direction: {direction!r}")

    if phase <= float(kfs[0]["t"]):
        return _kf_values(kfs[0])
    if phase >= float(kfs[-1]["t"]):
        return _kf_values(kfs[-1])

    for i in range(len(kfs) - 1):
        t0 = float(kfs[i]["t"])
        t1 = float(kfs[i + 1]["t"])
        if t0 <= phase <= t1:
            span = t1 - t0
            raw_u = 0.0 if span <= 0.0 else (phase - t0) / span
            w = apply_easing(raw_u, kfs[i].get("easing", default_easing))
            v0 = _kf_values(kfs[i])
            v1 = _kf_values(kfs[i + 1])
            return {key: v0[key] + (v1[key] - v0[key]) * w for key in rest}
    return _kf_values(kfs[-1])


# ---------------------------------------------------------------------------
# Rendering & enlarged zoom diagnostic helpers (pure stdlib)
# ---------------------------------------------------------------------------


def make_checkerboard(width: int, height: int, tile: int = 4) -> ImageRGBA:
    img = ImageRGBA.blank(width, height)
    d = img.data
    c0 = (42, 46, 53, 255)
    c1 = (62, 68, 78, 255)
    for y in range(height):
        ty = (y // tile) & 1
        row = y * width * 4
        for x in range(width):
            c = c0 if ((x // tile) & 1) == ty else c1
            p = row + x * 4
            d[p], d[p + 1], d[p + 2], d[p + 3] = c
    return img


def blend_over(dst: ImageRGBA, src_r: int, src_g: int, src_b: int, src_a: int, x: int, y: int) -> None:
    if src_a == 0 or x < 0 or y < 0 or x >= dst.width or y >= dst.height:
        return
    p = (y * dst.width + x) * 4
    d = dst.data
    if src_a == 255:
        d[p], d[p + 1], d[p + 2], d[p + 3] = src_r, src_g, src_b, 255
        return
    da = d[p + 3]
    sa_f = src_a / 255.0
    da_f = da / 255.0
    out_a = sa_f + da_f * (1.0 - sa_f)
    if out_a <= 0.0:
        return
    d[p] = int(round((src_r * sa_f + d[p] * da_f * (1.0 - sa_f)) / out_a))
    d[p + 1] = int(round((src_g * sa_f + d[p + 1] * da_f * (1.0 - sa_f)) / out_a))
    d[p + 2] = int(round((src_b * sa_f + d[p + 2] * da_f * (1.0 - sa_f)) / out_a))
    d[p + 3] = int(round(out_a * 255.0))


def composite_warped(
    dst: ImageRGBA,
    src: ImageRGBA,
    mat_world: Mat2D,
    clip_rect: tuple[float, float, float, float] | None = None,
    ox: int = 0,
    oy: int = 0,
) -> None:
    """Warp src via mat_world and Porter-Duff composite onto dst (shifted by ox, oy)."""
    inv = mat_inv(mat_world)
    if inv is None:
        return
    # Compute destination bounding box from transformed src corners
    corners = [
        mat_apply(mat_world, 0.0, 0.0),
        mat_apply(mat_world, float(src.width), 0.0),
        mat_apply(mat_world, 0.0, float(src.height)),
        mat_apply(mat_world, float(src.width), float(src.height)),
    ]
    wx0 = max(ox, int(math.floor(min(c[0] for c in corners))))
    wy0 = max(oy, int(math.floor(min(c[1] for c in corners))))
    wx1 = min(ox + dst.width, int(math.ceil(max(c[0] for c in corners))))
    wy1 = min(oy + dst.height, int(math.ceil(max(c[1] for c in corners))))
    if clip_rect is not None:
        wx0 = max(wx0, int(math.floor(clip_rect[0])))
        wy0 = max(wy0, int(math.floor(clip_rect[1])))
        wx1 = min(wx1, int(math.ceil(clip_rect[2])))
        wy1 = min(wy1, int(math.ceil(clip_rect[3])))

    ia, ib, itx, ic, id_, ity = inv
    sw, sh = src.width, src.height
    sdata = src.data
    for wy in range(wy0, wy1):
        dy = wy - oy
        sy_base = ic * (wx0 + 0.5) + id_ * (wy + 0.5) + ity
        sx_base = ia * (wx0 + 0.5) + ib * (wy + 0.5) + itx
        for wx in range(wx0, wx1):
            sx = int(math.floor(sx_base))
            sy = int(math.floor(sy_base))
            sx_base += ia
            sy_base += ic
            if 0 <= sx < sw and 0 <= sy < sh:
                p = (sy * sw + sx) * 4
                sa = sdata[p + 3]
                if sa > 0:
                    blend_over(dst, sdata[p], sdata[p + 1], sdata[p + 2], sa, wx - ox, dy)


def upscale_nearest(img: ImageRGBA, factor: int) -> ImageRGBA:
    if factor <= 1:
        return img.copy()
    nw, nh = img.width * factor, img.height * factor
    out = ImageRGBA.blank(nw, nh)
    sd = img.data
    dd = out.data
    for y in range(img.height):
        for x in range(img.width):
            sp = (y * img.width + x) * 4
            pixel = sd[sp : sp + 4]
            row_chunk = pixel * factor
            for dy in range(factor):
                dp = ((y * factor + dy) * nw + x * factor) * 4
                dd[dp : dp + factor * 4] = row_chunk
    return out


def draw_rect_outline(img: ImageRGBA, bbox: list[int], rgba: tuple[int, int, int, int], ox: int = 0, oy: int = 0) -> None:
    x0 = max(0, bbox[0] - ox)
    y0 = max(0, bbox[1] - oy)
    x1 = min(img.width - 1, bbox[2] - 1 - ox)
    y1 = min(img.height - 1, bbox[3] - 1 - oy)
    if x1 < x0 or y1 < y0:
        return
    r, g, b, a = rgba
    for x in range(x0, x1 + 1):
        blend_over(img, r, g, b, a, x, y0)
        blend_over(img, r, g, b, a, x, y1)
    for y in range(y0 + 1, y1):
        blend_over(img, r, g, b, a, x0, y)
        blend_over(img, r, g, b, a, x1, y)


def draw_crosshair(img: ImageRGBA, cx: float, cy: float, rgba: tuple[int, int, int, int], ox: int = 0, oy: int = 0, arm: int = 3) -> None:
    ix = int(round(cx)) - ox
    iy = int(round(cy)) - oy
    r, g, b, a = rgba
    for d in range(-arm, arm + 1):
        blend_over(img, r, g, b, a, ix + d, iy)
        blend_over(img, r, g, b, a, ix, iy + d)


def hstack(left: ImageRGBA, right: ImageRGBA, gap: int = 4) -> ImageRGBA:
    w = left.width + gap + right.width
    h = max(left.height, right.height)
    out = ImageRGBA.blank(w, h, (20, 22, 26, 255))
    for y in range(left.height):
        li = y * left.width * 4
        oi = y * w * 4
        out.data[oi : oi + left.width * 4] = left.data[li : li + left.width * 4]
    for y in range(right.height):
        ri = y * right.width * 4
        oi = (y * w + left.width + gap) * 4
        out.data[oi : oi + right.width * 4] = right.data[ri : ri + right.width * 4]
    return out


# ---------------------------------------------------------------------------
# Core validation engine
# ---------------------------------------------------------------------------


@dataclass
class PreparedLayer:
    spec: dict[str, Any]
    id: str
    role: str
    raw_image: ImageRGBA
    canvas_image: ImageRGBA
    alpha_mask: bytearray
    boundary: list[tuple[int, int]]
    components: list[dict[str, Any]]
    cutout_mask: bytearray | None
    clip_mask: bytearray | None
    offset: tuple[int, int]
    pivot: tuple[float, float]
    parent_attachment: tuple[float, float]
    child_attachment: tuple[float, float]
    joint_radius: float
    parent: str | None
    inherit_transform: bool
    decorative_regions: list[list[float]]
    overlap_zones: list[list[float]]


def _resolve_path(base_dir: Path, raw: str) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (base_dir / p)


def _load_manifest(manifest: dict[str, Any], base_dir: Path) -> tuple[int, int, list[PreparedLayer], ImageRGBA | None, list[dict[str, Any]]]:
    layers_raw = manifest.get("layers")
    if not isinstance(layers_raw, list) or not layers_raw:
        raise ValueError("Manifest must contain a non-empty 'layers' list")

    alpha_threshold = int(manifest.get("alpha_threshold", 16))
    ref_img: ImageRGBA | None = None
    if manifest.get("reference"):
        ref_img = read_png(_resolve_path(base_dir, manifest["reference"]))

    loaded_imgs: list[ImageRGBA] = []
    for entry in layers_raw:
        if "image" not in entry:
            raise ValueError(f"Layer {entry.get('id')!r} missing 'image'")
        loaded_imgs.append(read_png(_resolve_path(base_dir, entry["image"])))

    if "canvas" in manifest:
        cw, ch = int(manifest["canvas"][0]), int(manifest["canvas"][1])
    elif ref_img is not None:
        cw, ch = ref_img.width, ref_img.height
    else:
        cw = max(im.width + int(e.get("offset", [0, 0])[0]) for im, e in zip(loaded_imgs, layers_raw))
        ch = max(im.height + int(e.get("offset", [0, 0])[1]) for im, e in zip(loaded_imgs, layers_raw))

    if ref_img is not None and (ref_img.width != cw or ref_img.height != ch):
        ref_img = place_on_canvas(ref_img, cw, ch, (0, 0))

    prep_layers: list[PreparedLayer] = []
    setup_defects: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for idx, (entry, raw_img) in enumerate(zip(layers_raw, loaded_imgs)):
        lid = str(entry.get("id") or f"layer_{idx}")
        if lid in seen_ids:
            raise ValueError(f"Duplicate layer id {lid!r}")
        seen_ids.add(lid)

        role = entry.get("role")
        if role is None:
            role = "articulated" if (entry.get("motion") or entry.get("parent")) else "static"
        if role not in ("static", "articulated", "decorative"):
            raise ValueError(f"Layer {lid!r}: unsupported role {role!r}")

        off_raw = entry.get("offset")
        if off_raw is None:
            offset = (0, 0)
            if (raw_img.width != cw or raw_img.height != ch) and role == "articulated" and not entry.get("allow_unaligned_trim"):
                setup_defects.append({
                    "code": "coordinate_mismatch",
                    "layer": lid,
                    "detail": (
                        f"Trimmed layer image ({raw_img.width}x{raw_img.height}) differs from canvas "
                        f"({cw}x{ch}) without explicit 'offset'; pivot coordinates may shift."
                    ),
                    "remediation": "Export on shared canvas bounds or declare explicit 'offset': [ox, oy].",
                })
        else:
            offset = (int(off_raw[0]), int(off_raw[1]))

        canvas_img = place_on_canvas(raw_img, cw, ch, offset)

        cutout_mask: bytearray | None = None
        if entry.get("mask"):
            m_img = place_on_canvas(read_png(_resolve_path(base_dir, entry["mask"])), cw, ch, offset if entry.get("mask_uses_offset") else (0, 0))
            cutout_mask = image_to_mask(m_img, alpha_threshold)
            if entry.get("mask_mode", "verify") == "apply":
                masked = canvas_img.copy()
                d = masked.data
                for p_idx in range(cw * ch):
                    if not cutout_mask[p_idx]:
                        d[p_idx * 4 + 3] = 0
                canvas_img = masked

        clip_mask: bytearray | None = None
        if entry.get("clip_mask"):
            cm_img = place_on_canvas(read_png(_resolve_path(base_dir, entry["clip_mask"])), cw, ch, (0, 0))
            clip_mask = image_to_mask(cm_img, alpha_threshold)

        amask = alpha_mask(canvas_img, alpha_threshold)
        comps = connected_components(amask, cw, ch)
        bpts = boundary_pixels(amask, cw, ch)

        default_pt = (cw / 2.0, ch / 2.0)
        if comps:
            default_pt = (float(comps[0]["centroid"][0]), float(comps[0]["centroid"][1]))
        pivot_raw = entry.get("pivot") or entry.get("attachment") or default_pt
        pivot = (float(pivot_raw[0]), float(pivot_raw[1]))
        attach_raw = entry.get("attachment") or pivot
        p_attach_raw = entry.get("parent_attachment") or attach_raw
        c_attach_raw = entry.get("child_attachment") or attach_raw

        prep_layers.append(
            PreparedLayer(
                spec=entry,
                id=lid,
                role=role,
                raw_image=raw_img,
                canvas_image=canvas_img,
                alpha_mask=amask,
                boundary=bpts,
                components=comps,
                cutout_mask=cutout_mask,
                clip_mask=clip_mask,
                offset=offset,
                pivot=pivot,
                parent_attachment=(float(p_attach_raw[0]), float(p_attach_raw[1])),
                child_attachment=(float(c_attach_raw[0]), float(c_attach_raw[1])),
                joint_radius=float(entry.get("joint_radius", 6.0)),
                parent=entry.get("parent"),
                inherit_transform=bool(entry.get("inherit_transform", True)),
                decorative_regions=[list(r) for r in entry.get("decorative_regions", [])],
                overlap_zones=[list(r) for r in entry.get("overlap_zones", [])],
            )
        )

    # Validate parent references and detect hierarchy cycles
    by_id = {l.id: l for l in prep_layers}
    for l in prep_layers:
        if l.parent is not None and l.parent not in by_id:
            raise ValueError(f"Layer {l.id!r}: unknown parent {l.parent!r}")
        seen = {l.id}
        cur = l.parent
        while cur is not None:
            if cur in seen:
                raise ValueError(f"Cycle detected in parent hierarchy involving {l.id!r}")
            seen.add(cur)
            cur = by_id[cur].parent

    return cw, ch, prep_layers, ref_img, setup_defects


def _world_matrices(layers: list[PreparedLayer], t: float) -> dict[str, Mat2D]:
    by_id = {l.id: l for l in layers}
    cache: dict[str, Mat2D] = {}

    def compute(lid: str) -> Mat2D:
        if lid in cache:
            return cache[lid]
        layer = by_id[lid]
        pose = eval_motion(layer.spec.get("motion"), t)
        local = mat_local(layer.pivot, pose["tx"], pose["ty"], pose["rotate"], pose["sx"], pose["sy"])
        if layer.parent is not None and layer.inherit_transform:
            world = mat_mul(compute(layer.parent), local)
        else:
            world = local
        cache[lid] = world
        return world

    for l in layers:
        compute(l.id)
    return cache


def _sample_times(
    layers: list[PreparedLayer],
    cycles: int,
    samples_per_segment: int,
    playback: str = "continuous",
    max_time: float | None = None,
) -> tuple[float, list[float], list[float], float, int]:
    motion_layers = [
        l for l in layers
        if isinstance(l.spec.get("motion"), dict)
    ]
    valid_animated = [
        l for l in motion_layers
        if float(l.spec["motion"].get("duration", 0.0)) > 0.0
        and len(l.spec["motion"].get("keyframes") or []) >= 2
    ]
    if not valid_animated:
        return 0.0, [0.0], [], 0.0, 0

    durations = [float(l.spec["motion"]["duration"]) for l in valid_animated]
    cycle_period = max(durations)
    eps = max(1e-4, min(durations) * 1e-4)

    # Determine target observation window accounting for per-layer delays and playback mode.
    target_ends: list[float] = []
    for l in valid_animated:
        m = l.spec["motion"]
        dur = float(m["duration"])
        delay = max(0.0, float(m.get("delay", 0.0)))
        iters = m.get("iterations", "infinite")
        if playback == "one-shot":
            req_iters = float(iters) if iters != "infinite" else 1.0
            target_ends.append(delay + req_iters * dur)
        else:
            target_ends.append(delay + max(1, cycles) * dur)

    natural_end = max(target_ends) if target_ends else 0.0
    end_t = float(max_time) if max_time is not None else natural_end
    end_t = max(0.0, end_t)

    times: set[float] = {0.0, round(end_t, 7)}
    boundaries: set[float] = set()

    # Sample each animated layer at its own real wall-clock keyframes, delays, directions & boundaries.
    for l in valid_animated:
        m = l.spec["motion"]
        dur = float(m["duration"])
        delay = max(0.0, float(m.get("delay", 0.0)))
        direction = str(m.get("direction", "normal"))
        iters = m.get("iterations", "infinite")
        layer_eps = max(1e-4, dur * 1e-4)

        if delay > 0.0 and delay <= end_t + layer_eps:
            for dt in (delay - layer_eps, delay, delay + layer_eps):
                if 0.0 <= dt <= end_t:
                    times.add(round(dt, 7))

        if end_t < delay - layer_eps:
            continue

        norm_pts = {0.0, 0.5, 1.0}
        for kf in m.get("keyframes") or []:
            norm_pts.add(max(0.0, min(1.0, float(kf["t"]))))

        max_iter_in_window = int(math.floor((end_t - delay) / dur)) + 1
        if iters != "infinite":
            max_iter_in_window = min(max_iter_in_window, max(1, int(math.ceil(float(iters)))))

        for k in range(max_iter_in_window):
            iter_start = delay + k * dur
            if iter_start > end_t + layer_eps:
                break
            if direction == "normal":
                reversed_iter = False
            elif direction == "reverse":
                reversed_iter = True
            elif direction == "alternate":
                reversed_iter = (k % 2 == 1)
            elif direction == "alternate-reverse":
                reversed_iter = (k % 2 == 0)
            else:
                reversed_iter = False

            real_us = sorted({(1.0 - u) if reversed_iter else u for u in norm_pts})
            for i in range(len(real_us) - 1):
                a, b = real_us[i], real_us[i + 1]
                for s in range(max(1, samples_per_segment)):
                    u = a + (b - a) * (s / max(1, samples_per_segment))
                    t_val = iter_start + u * dur
                    if 0.0 <= t_val <= end_t:
                        times.add(round(t_val, 7))
            for u in real_us:
                t_val = iter_start + u * dur
                if 0.0 <= t_val <= end_t:
                    times.add(round(t_val, 7))

            bt = delay + (k + 1) * dur
            if bt <= end_t + layer_eps:
                boundaries.add(round(bt, 7))
                for dt in (bt - layer_eps, bt, bt + layer_eps):
                    if 0.0 <= dt <= end_t:
                        times.add(round(dt, 7))

        if iters != "infinite":
            total_end = delay + float(iters) * dur
            if total_end <= end_t + layer_eps:
                for dt in (total_end - layer_eps, total_end, total_end + layer_eps):
                    if 0.0 <= dt <= end_t:
                        times.add(round(dt, 7))

    sorted_times = sorted(times)
    max_sampled = sorted_times[-1] if sorted_times else 0.0

    # Count only complete cycles genuinely sampled AFTER each layer's delay.
    layer_completed: list[int] = []
    for l in motion_layers:
        if l.spec.get("intentional_hold") or l.spec.get("allow_static"):
            continue
        m = l.spec["motion"]
        dur = float(m.get("duration", 0.0))
        kfs = m.get("keyframes") or []
        if dur <= 0.0 or len(kfs) < 2:
            layer_completed.append(0)
            continue
        delay = max(0.0, float(m.get("delay", 0.0)))
        active_span = max(0.0, max_sampled - delay)
        iters = m.get("iterations", "infinite")
        if iters != "infinite":
            active_span = min(active_span, float(iters) * dur)
        layer_completed.append(int(math.floor((active_span + eps) / dur)))

    cycles_checked = min(layer_completed) if layer_completed else 0
    return cycle_period, sorted_times, sorted(boundaries), end_t, cycles_checked


def _in_joint_zone(x: int, y: int, layer: PreparedLayer, extra: float = 2.0) -> bool:
    for r in layer.overlap_zones:
        if r[0] <= x < r[2] and r[1] <= y < r[3]:
            return True
    if layer.spec.get("pivot") or layer.spec.get("attachment") or layer.spec.get("parent_attachment"):
        ax, ay = layer.parent_attachment
        rad = layer.joint_radius + extra
        dx = (x + 0.5) - ax
        dy = (y + 0.5) - ay
        if dx * dx + dy * dy <= rad * rad:
            return True
    return False


def _raster_joint_gap(
    parent: PreparedLayer,
    child: PreparedLayer,
    m_parent: Mat2D,
    m_child: Mat2D,
    alpha_threshold: int,
) -> tuple[float, tuple[float, float], tuple[float, float]]:
    """Measure pixel gap between warped parent and child opaque pixels around the joint."""
    pw = mat_apply(m_parent, *child.parent_attachment)
    cw = mat_apply(m_child, *child.child_attachment)
    anchor_dist = math.hypot(pw[0] - cw[0], pw[1] - cw[1])
    inv_p = mat_inv(m_parent)
    inv_c = mat_inv(m_child)
    if inv_p is None or inv_c is None:
        return float("inf"), pw, cw

    mid_x = 0.5 * (pw[0] + cw[0])
    mid_y = 0.5 * (pw[1] + cw[1])
    half = int(math.ceil(max(child.joint_radius * 2.5, 16.0) + anchor_dist * 0.6))
    half = min(half, 96)  # Keep local window fast even for huge detachments
    wx0 = int(math.floor(mid_x)) - half
    wx1 = int(math.ceil(mid_x)) + half + 1
    wy0 = int(math.floor(mid_y)) - half
    wy1 = int(math.ceil(mid_y)) + half + 1

    p_img, c_img = parent.canvas_image, child.canvas_image
    pw_w, pw_h = p_img.width, p_img.height
    cw_w, cw_h = c_img.width, c_img.height
    pd, cd = p_img.data, c_img.data

    p_pts: list[tuple[int, int]] = []
    c_pts: list[tuple[int, int]] = []
    p_set: set[tuple[int, int]] = set()
    c_set: set[tuple[int, int]] = set()

    for wy in range(wy0, wy1):
        fy = wy + 0.5
        for wx in range(wx0, wx1):
            fx = wx + 0.5
            psx, psy = mat_apply(inv_p, fx, fy)
            p_hit = False
            ipsx, ipsy = int(math.floor(psx)), int(math.floor(psy))
            if 0 <= ipsx < pw_w and 0 <= ipsy < pw_h:
                if pd[(ipsy * pw_w + ipsx) * 4 + 3] >= alpha_threshold:
                    p_hit = True

            csx, csy = mat_apply(inv_c, fx, fy)
            c_hit = False
            icsx, icsy = int(math.floor(csx)), int(math.floor(csy))
            if 0 <= icsx < cw_w and 0 <= icsy < cw_h:
                if cd[(icsy * cw_w + icsx) * 4 + 3] >= alpha_threshold:
                    c_hit = True

            if p_hit and c_hit:
                return 0.0, pw, cw
            if p_hit:
                p_pts.append((wx, wy))
                p_set.add((wx, wy))
            if c_hit:
                c_pts.append((wx, wy))
                c_set.add((wx, wy))

    if not p_pts or not c_pts:
        return max(anchor_dist, float(half)), pw, cw

    # Restrict to local boundary pixels for O(perimeter) distance
    p_edge = [pt for pt in p_pts if any((pt[0] + dx, pt[1] + dy) not in p_set for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    c_edge = [pt for pt in c_pts if any((pt[0] + dx, pt[1] + dy) not in c_set for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    return min_point_set_distance(p_edge or p_pts, c_edge or c_pts), pw, cw


def validate_manifest(
    manifest: dict[str, Any],
    base_dir: Path,
    *,
    cycles_override: int | None = None,
    samples_override: int | None = None,
    max_time_override: float | None = None,
    zoom_dir: Path | None = None,
    zoom_factor: int = 6,
) -> dict[str, Any]:
    cw, ch, layers, ref_img, defects = _load_manifest(manifest, base_dir)
    by_id = {l.id: l for l in layers}

    alpha_threshold = int(manifest.get("alpha_threshold", 16))
    color_tolerance = float(manifest.get("color_tolerance", 45.0))
    attach_tolerance = float(manifest.get("attach_tolerance_px", 1.5))
    contact_tolerance = float(manifest.get("contact_tolerance_px", 1.5))
    playback = str(manifest.get("playback", "continuous"))
    cycles = int(cycles_override if cycles_override is not None else manifest.get("cycles", 3))
    samples = int(samples_override if samples_override is not None else manifest.get("samples_per_segment", 8))
    max_time = max_time_override if max_time_override is not None else manifest.get("max_time")
    if max_time is not None:
        max_time = float(max_time)

    decorative_summary: list[dict[str, Any]] = []
    highlight_pixels_by_defect: dict[int, list[tuple[int, int]]] = {}
    defect_context: dict[int, dict[str, Any]] = {}

    def add_defect(entry: dict[str, Any], pixels: list[tuple[int, int]] | None = None, ctx: dict[str, Any] | None = None) -> None:
        idx = len(defects)
        defects.append(entry)
        if pixels:
            highlight_pixels_by_defect[idx] = pixels
        if ctx:
            defect_context[idx] = ctx

    # ------------------------------------------------------------------
    # 1. Structural connectivity vs decorative elements
    # ------------------------------------------------------------------
    for layer in layers:
        if layer.role == "decorative":
            decorative_summary.append({
                "layer": layer.id,
                "components": len(layer.components),
                "total_pixels": sum(c["count"] for c in layer.components),
                "bboxes": [c["bbox"] for c in layer.components],
            })
            continue

        if layer.spec.get("allow_disconnected"):
            continue

        expected_n = int(layer.spec.get("expected_components", 1))
        if len(layer.components) > expected_n:
            main = layer.components[0]
            main_edge = component_boundary(main["pixels"], layer.alpha_mask, cw, ch)
            for comp in layer.components[expected_n:]:
                if bbox_inside_any(comp["bbox"], layer.decorative_regions):
                    decorative_summary.append({
                        "layer": layer.id,
                        "region": comp["bbox"],
                        "components": 1,
                        "total_pixels": comp["count"],
                    })
                    continue
                comp_edge = component_boundary(comp["pixels"], layer.alpha_mask, cw, ch)
                dist = round(min_point_set_distance(comp_edge, main_edge), 2)
                add_defect(
                    {
                        "code": "detached_component",
                        "layer": layer.id,
                        "pixel_count": comp["count"],
                        "bbox": comp["bbox"],
                        "centroid": comp["centroid"],
                        "distance_to_main_px": dist,
                        "detail": (
                            f"Structural layer {layer.id!r} has a disconnected component of "
                            f"{comp['count']} px at {comp['bbox']} ({dist} px from main body)."
                        ),
                        "remediation": (
                            "Reconnect the detached extremity to its parent geometry, remove stray "
                            "cutout debris, or declare it explicitly as role='decorative' / decorative_regions."
                        ),
                    },
                    pixels=comp["pixels"],
                    ctx={"time": 0.0, "mode": "layer", "layer": layer.id},
                )

    # ------------------------------------------------------------------
    # 2. Base & parent cleanliness (residual / duplicate moving fragments)
    # ------------------------------------------------------------------
    static_layers = [l for l in layers if l.role == "static"]
    articulated_layers = [l for l in layers if l.role == "articulated"]

    # Check every moving layer against every static layer AND its own articulated parent
    residual_pairs: list[tuple[PreparedLayer, PreparedLayer]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for m_layer in articulated_layers:
        for s_layer in static_layers:
            if (s_layer.id, m_layer.id) not in seen_pairs:
                residual_pairs.append((s_layer, m_layer))
                seen_pairs.add((s_layer.id, m_layer.id))
        if m_layer.parent is not None and m_layer.parent in by_id:
            p_layer = by_id[m_layer.parent]
            if p_layer.id != m_layer.id and (p_layer.id, m_layer.id) not in seen_pairs:
                residual_pairs.append((p_layer, m_layer))
                seen_pairs.add((p_layer.id, m_layer.id))

    secondary_px_by_layer: dict[str, set[tuple[int, int]]] = {}
    for host_id in {pair[0].id for pair in residual_pairs}:
        host_layer = by_id[host_id]
        exp_n = int(host_layer.spec.get("expected_components", 1))
        sec: set[tuple[int, int]] = set()
        if len(host_layer.components) > exp_n:
            for comp in host_layer.components[exp_n:]:
                sec.update(comp["pixels"])
        secondary_px_by_layer[host_id] = sec

    for host_layer, m_layer in residual_pairs:
        if m_layer.spec.get("base_underlaps_moving"):
            continue
        s_data = host_layer.canvas_image.data
        s_mask = host_layer.alpha_mask
        m_data = m_layer.canvas_image.data
        m_mask = m_layer.alpha_mask
        secondary_host_px = secondary_px_by_layer[host_layer.id]
        residual_mask = bytearray(cw * ch)
        color_dists: list[float] = []

        for y in range(ch):
            off = y * cw
            for x in range(cw):
                idx = off + x
                if not (s_mask[idx] and m_mask[idx]):
                    continue
                if _in_joint_zone(x, y, m_layer):
                    continue
                if bbox_inside_any([x, y, x + 1, y + 1], host_layer.decorative_regions):
                    continue
                p = idx * 4
                dr = s_data[p] - m_data[p]
                dg = s_data[p + 1] - m_data[p + 1]
                db = s_data[p + 2] - m_data[p + 2]
                cdist = math.sqrt(dr * dr + dg * dg + db * db)
                is_orphan = (x, y) in secondary_host_px
                # Also detect edge fringes / semi-transparent cutout remnants on host
                is_fringe = s_data[p + 3] < 220 and cdist <= color_tolerance * 1.6
                if cdist <= color_tolerance or is_orphan or is_fringe:
                    residual_mask[idx] = 1
                    color_dists.append(cdist)

        r_comps = connected_components(residual_mask, cw, ch)
        for comp in r_comps:
            mean_cd = round(sum(color_dists) / len(color_dists), 2) if color_dists else 0.0
            add_defect(
                {
                    "code": "base_residual",
                    "layer": host_layer.id,
                    "moving_layer": m_layer.id,
                    "pixel_count": comp["count"],
                    "bbox": comp["bbox"],
                    "mean_color_distance": mean_cd,
                    "detail": (
                        f"Layer {host_layer.id!r} retains {comp['count']} residual pixels "
                        f"under moving layer {m_layer.id!r} at {comp['bbox']} outside the joint overlap."
                    ),
                    "remediation": (
                        f"Erase duplicated pixels of {m_layer.id!r} from {host_layer.id!r} "
                        "outside the joint overlap zone and reconstruct underlying material if needed."
                    ),
                },
                pixels=comp["pixels"],
                ctx={"time": 0.0, "mode": "exposed_base" if host_layer.role == "static" else "layer", "layer": host_layer.id},
            )

    # ------------------------------------------------------------------
    # 3. Cutout mask completeness & leakage + reference silhouette check
    # ------------------------------------------------------------------
    for layer in layers:
        if layer.cutout_mask is None:
            continue
        mask_mode = layer.spec.get("mask_mode", "verify")
        raw_full = place_on_canvas(layer.raw_image, cw, ch, layer.offset)
        raw_alpha = alpha_mask(raw_full, alpha_threshold)

        if mask_mode == "verify":
            # Leakage: opaque pixels in layer outside its cutout mask
            leak_mask = bytearray(cw * ch)
            for idx in range(cw * ch):
                if layer.alpha_mask[idx] and not layer.cutout_mask[idx]:
                    leak_mask[idx] = 1
            for comp in connected_components(leak_mask, cw, ch):
                add_defect(
                    {
                        "code": "mask_leakage",
                        "layer": layer.id,
                        "pixel_count": comp["count"],
                        "bbox": comp["bbox"],
                        "detail": (
                            f"Layer {layer.id!r} has {comp['count']} opaque pixels leaking outside "
                            f"its cutout mask at {comp['bbox']}."
                        ),
                        "remediation": "Expand the cutout mask to cover the full part or clean leaked pixels outside the mask.",
                    },
                    pixels=comp["pixels"],
                    ctx={"time": 0.0, "mode": "layer", "layer": layer.id},
                )
        elif mask_mode == "apply":
            # Check if mask truncated part of the source shape leaving uncovered orphan regions
            clipped_out = bytearray(cw * ch)
            for idx in range(cw * ch):
                if raw_alpha[idx] and not layer.cutout_mask[idx]:
                    clipped_out[idx] = 1
            # Pixels clipped out that are NOT covered by any other layer
            other_union = bytearray(cw * ch)
            for other in layers:
                if other.id == layer.id:
                    continue
                for idx in range(cw * ch):
                    if other.alpha_mask[idx]:
                        other_union[idx] = 1
            uncovered = bytearray(cw * ch)
            for idx in range(cw * ch):
                if clipped_out[idx] and not other_union[idx]:
                    uncovered[idx] = 1
            for comp in connected_components(uncovered, cw, ch):
                add_defect(
                    {
                        "code": "mask_incomplete",
                        "layer": layer.id,
                        "pixel_count": comp["count"],
                        "bbox": comp["bbox"],
                        "detail": (
                            f"Cutout mask for {layer.id!r} omits {comp['count']} pixels at {comp['bbox']} "
                            "that are not owned by any other layer."
                        ),
                        "remediation": "Extend the cutout mask to include the complete part silhouette.",
                    },
                    pixels=comp["pixels"],
                    ctx={"time": 0.0, "mode": "rest", "layer": layer.id},
                )

        # In either mode, if a moving layer's cutout mask still has matching pixels left on static base
        if layer.role == "articulated" and not layer.spec.get("base_underlaps_moving"):
            for s_layer in static_layers:
                uncut = bytearray(cw * ch)
                s_data = s_layer.canvas_image.data
                m_data = layer.canvas_image.data
                for y in range(ch):
                    off = y * cw
                    for x in range(cw):
                        idx = off + x
                        if not (layer.cutout_mask[idx] and s_layer.alpha_mask[idx]):
                            continue
                        if _in_joint_zone(x, y, layer):
                            continue
                        if layer.alpha_mask[idx]:
                            continue  # Already covered by base_residual check
                        # Pixel is inside moving mask, absent from moving layer, still sitting on static base!
                        uncut[idx] = 1
                for comp in connected_components(uncut, cw, ch):
                    # Flag only if not covered by main static body of a different color (i.e. isolated or edge)
                    if comp["count"] > 0:
                        add_defect(
                            {
                                "code": "mask_incomplete",
                                "layer": layer.id,
                                "static_layer": s_layer.id,
                                "pixel_count": comp["count"],
                                "bbox": comp["bbox"],
                                "detail": (
                                    f"Cutout mask for {layer.id!r} covers {comp['count']} pixels at "
                                    f"{comp['bbox']} that remained on {s_layer.id!r} instead of {layer.id!r}."
                                ),
                                "remediation": "Re-extract the moving layer using the complete mask and clear those pixels from the base.",
                            },
                            pixels=comp["pixels"],
                            ctx={"time": 0.0, "mode": "exposed_base", "layer": s_layer.id},
                        )

    # Reference silhouette conservation check (neutral rest composite vs uncut reference)
    if ref_img is not None:
        ref_mask = alpha_mask(ref_img, alpha_threshold)
        comp_mask = bytearray(cw * ch)
        for layer in layers:
            for idx in range(cw * ch):
                if layer.alpha_mask[idx]:
                    comp_mask[idx] = 1
        missing = bytearray(cw * ch)
        for idx in range(cw * ch):
            if ref_mask[idx] and not comp_mask[idx]:
                missing[idx] = 1
        for comp in connected_components(missing, cw, ch):
            if comp["count"] >= 2:
                add_defect(
                    {
                        "code": "mask_incomplete",
                        "layer": "composite",
                        "pixel_count": comp["count"],
                        "bbox": comp["bbox"],
                        "detail": (
                            f"Assembled rest pose is missing {comp['count']} pixels of the reference "
                            f"silhouette at {comp['bbox']} (incomplete mask or cutout gap)."
                        ),
                        "remediation": "Repair cutout masks or layer separation so the neutral assembly restores the reference silhouette.",
                    },
                    pixels=comp["pixels"],
                    ctx={"time": 0.0, "mode": "rest", "layer": "composite"},
                )

    # ------------------------------------------------------------------
    # 4. Articulation, transform hierarchy, temporal & dynamic clip checks
    # ------------------------------------------------------------------
    has_motion_decl = any(isinstance(l.spec.get("motion"), dict) for l in layers)
    cycle_period, sample_times, cycle_boundaries, observed_end_t, observed_cycles = _sample_times(
        layers, cycles, samples, playback=playback, max_time=max_time
    )
    world_by_t = {t: _world_matrices(layers, t) for t in sample_times}
    temporal_defect_start = len(defects)

    # Find timestamp of maximum overall motion amplitude (for extreme inspection render)
    extreme_t = 0.0
    max_motion_score = -1.0
    for t in sample_times:
        score = 0.0
        for layer in layers:
            p = eval_motion(layer.spec.get("motion"), t)
            score += abs(p["rotate"]) + math.hypot(p["tx"], p["ty"]) + abs(p["sx"] - 1.0) * 50.0 + abs(p["sy"] - 1.0) * 50.0
        if score > max_motion_score:
            max_motion_score = score
            extreme_t = t

    # 4a. Pivot geometry check at rest (catches trimmed offsets or misplaced pivots)
    for layer in layers:
        if layer.parent is None:
            continue
        parent = by_id[layer.parent]
        p_dist = min_dist_point_to_mask(
            layer.parent_attachment[0], layer.parent_attachment[1], parent.alpha_mask, cw, ch, int(layer.joint_radius) + 8
        )
        c_dist = min_dist_point_to_mask(
            layer.child_attachment[0], layer.child_attachment[1], layer.alpha_mask, cw, ch, int(layer.joint_radius) + 8
        )
        limit = layer.joint_radius + 2.0
        if p_dist > limit or c_dist > limit:
            ax, ay = int(round(layer.child_attachment[0])), int(round(layer.child_attachment[1]))
            p_txt = f"{p_dist:.1f}px" if math.isfinite(p_dist) else f">{int(layer.joint_radius) + 8}px"
            c_txt = f"{c_dist:.1f}px" if math.isfinite(c_dist) else f">{int(layer.joint_radius) + 8}px"
            add_defect(
                {
                    "code": "pivot_off_geometry",
                    "layer": layer.id,
                    "parent": parent.id,
                    "parent_distance_px": round(p_dist, 2) if math.isfinite(p_dist) else None,
                    "child_distance_px": round(c_dist, 2) if math.isfinite(c_dist) else None,
                    "bbox": [max(0, ax - 8), max(0, ay - 8), min(cw, ax + 8), min(ch, ay + 8)],
                    "detail": (
                        f"Joint attachment for {layer.id!r} -> {parent.id!r} does not lie on opaque "
                        f"geometry at rest (parent_dist={p_txt}, child_dist={c_txt})."
                    ),
                    "remediation": "Align pivot/attachment coordinates in the shared canvas space and verify trimmed layer offsets.",
                },
                ctx={"time": 0.0, "mode": "joint", "layer": layer.id, "parent": parent.id},
            )

    # 4b. Kinematic joint continuity + raster joint contact across all cycles
    joint_worst_t: dict[str, float] = {}
    for layer in layers:
        if layer.parent is None:
            continue
        parent = by_id[layer.parent]
        worst_gap = 0.0
        worst_t = 0.0
        worst_pw = layer.parent_attachment
        worst_cw = layer.child_attachment

        for t in sample_times:
            mats = world_by_t[t]
            pw = mat_apply(mats[parent.id], *layer.parent_attachment)
            cw_pt = mat_apply(mats[layer.id], *layer.child_attachment)
            gap = math.hypot(pw[0] - cw_pt[0], pw[1] - cw_pt[1])
            if gap > worst_gap:
                worst_gap = gap
                worst_t = t
                worst_pw = pw
                worst_cw = cw_pt

        joint_worst_t[layer.id] = worst_t if worst_gap > attach_tolerance else extreme_t

        if worst_gap > attach_tolerance:
            worst_cycle = (int(worst_t // cycle_period) + 1) if cycle_period > 0 else 1
            bx0 = int(math.floor(min(worst_pw[0], worst_cw[0]) - layer.joint_radius))
            by0 = int(math.floor(min(worst_pw[1], worst_cw[1]) - layer.joint_radius))
            bx1 = int(math.ceil(max(worst_pw[0], worst_cw[0]) + layer.joint_radius))
            by1 = int(math.ceil(max(worst_pw[1], worst_cw[1]) + layer.joint_radius))
            cause = (
                "Child layer does not inherit parent transform (sibling animation)."
                if not layer.inherit_transform
                else "Child attachment diverges from parent transform during playback."
            )
            add_defect(
                {
                    "code": "joint_detachment",
                    "layer": layer.id,
                    "parent": parent.id,
                    "max_gap_px": round(worst_gap, 2),
                    "worst_time": round(worst_t, 4),
                    "worst_cycle": worst_cycle,
                    "inherit_transform": layer.inherit_transform,
                    "parent_anchor_world": [round(worst_pw[0], 2), round(worst_pw[1], 2)],
                    "child_anchor_world": [round(worst_cw[0], 2), round(worst_cw[1], 2)],
                    "bbox": [max(0, bx0), max(0, by0), min(cw, bx1), min(ch, by1)],
                    "detail": (
                        f"Layer {layer.id!r} detaches from parent {parent.id!r} by "
                        f"{worst_gap:.2f} px at t={worst_t:.3f}s (cycle {worst_cycle}). {cause}"
                    ),
                    "remediation": (
                        "Nest the dependent part under its parent transform hierarchy and align "
                        "attachment/pivot coordinates in the shared coordinate space."
                    ),
                },
                ctx={
                    "time": worst_t,
                    "mode": "joint",
                    "layer": layer.id,
                    "parent": parent.id,
                    "parent_anchor": worst_pw,
                    "child_anchor": worst_cw,
                },
            )
        else:
            # Kinematically attached — verify physical raster contact at rest, mid-keyframes & extrema!
            check_ts = sorted({0.0, extreme_t, *[t for i, t in enumerate(sample_times) if i % max(1, len(sample_times) // 16) == 0]})
            worst_r_gap = 0.0
            worst_r_t = 0.0
            worst_r_pw = layer.parent_attachment
            worst_r_cw = layer.child_attachment
            for t in check_ts:
                mats = world_by_t[t]
                rgap, rpw, rcw = _raster_joint_gap(parent, layer, mats[parent.id], mats[layer.id], alpha_threshold)
                if rgap > worst_r_gap:
                    worst_r_gap = rgap
                    worst_r_t = t
                    worst_r_pw = rpw
                    worst_r_cw = rcw
            if worst_r_gap > contact_tolerance:
                joint_worst_t[layer.id] = worst_r_t
                worst_cycle = (int(worst_r_t // cycle_period) + 1) if cycle_period > 0 else 1
                bx0 = int(math.floor(min(worst_r_pw[0], worst_r_cw[0]) - layer.joint_radius))
                by0 = int(math.floor(min(worst_r_pw[1], worst_r_cw[1]) - layer.joint_radius))
                bx1 = int(math.ceil(max(worst_r_pw[0], worst_r_cw[0]) + layer.joint_radius))
                by1 = int(math.ceil(max(worst_r_pw[1], worst_r_cw[1]) + layer.joint_radius))
                add_defect(
                    {
                        "code": "joint_contact_loss",
                        "layer": layer.id,
                        "parent": parent.id,
                        "gap_px": round(worst_r_gap, 2),
                        "worst_time": round(worst_r_t, 4),
                        "worst_cycle": worst_cycle,
                        "bbox": [max(0, bx0), max(0, by0), min(cw, bx1), min(ch, by1)],
                        "detail": (
                            f"Visible raster gap of {worst_r_gap:.2f} px opens between {layer.id!r} "
                            f"and {parent.id!r} at t={worst_r_t:.3f}s (cycle {worst_cycle}) despite matching pivot."
                        ),
                        "remediation": "Extend opaque joint overlap behind the pivot so rotating the part never exposes a seam gap.",
                    },
                    ctx={
                        "time": worst_r_t,
                        "mode": "joint",
                        "layer": layer.id,
                        "parent": parent.id,
                        "parent_anchor": worst_r_pw,
                        "child_anchor": worst_r_cw,
                    },
                )

    # 4c. Dynamic clipping against clip rect / clip mask / canvas bounds across full motion
    for layer in layers:
        if layer.spec.get("allow_clip") or not layer.boundary:
            continue
        clip_raw = layer.spec.get("clip")
        clip_rect = (
            (float(clip_raw[0]), float(clip_raw[1]), float(clip_raw[2]), float(clip_raw[3]))
            if clip_raw is not None
            else (0.0, 0.0, float(cw), float(ch))
        )
        worst_clip_count = 0
        worst_clip_t = 0.0
        worst_clip_pts: list[tuple[int, int]] = []

        for t in sample_times:
            mat = world_by_t[t][layer.id]
            clipped: list[tuple[int, int]] = []
            for bx, by in layer.boundary:
                wx, wy = mat_apply(mat, bx + 0.5, by + 0.5)
                out_rect = (
                    wx < clip_rect[0] - 0.5
                    or wx > clip_rect[2] + 0.5
                    or wy < clip_rect[1] - 0.5
                    or wy > clip_rect[3] + 0.5
                )
                out_cmask = False
                if not out_rect and layer.clip_mask is not None:
                    ix, iy = int(math.floor(wx)), int(math.floor(wy))
                    if 0 <= ix < cw and 0 <= iy < ch:
                        if not layer.clip_mask[iy * cw + ix]:
                            out_cmask = True
                    else:
                        out_cmask = True
                if out_rect or out_cmask:
                    clipped.append((max(0, min(cw - 1, int(round(wx)))), max(0, min(ch - 1, int(round(wy))))))
            if len(clipped) > worst_clip_count:
                worst_clip_count = len(clipped)
                worst_clip_t = t
                worst_clip_pts = clipped

        if worst_clip_count > 0:
            xs = [p[0] for p in worst_clip_pts]
            ys = [p[1] for p in worst_clip_pts]
            bbox = [max(0, min(xs) - 2), max(0, min(ys) - 2), min(cw, max(xs) + 3), min(ch, max(ys) + 3)]
            worst_cycle = (int(worst_clip_t // cycle_period) + 1) if cycle_period > 0 else 1
            add_defect(
                {
                    "code": "dynamic_clipping",
                    "layer": layer.id,
                    "clipped_boundary_pixels": worst_clip_count,
                    "worst_time": round(worst_clip_t, 4),
                    "worst_cycle": worst_cycle,
                    "clip_bounds": list(clip_rect),
                    "bbox": bbox,
                    "detail": (
                        f"Layer {layer.id!r} clips {worst_clip_count} boundary pixels against its "
                        f"clip/mask/canvas bounds at t={worst_clip_t:.3f}s (cycle {worst_cycle})."
                    ),
                    "remediation": (
                        "Expand the clip region, mask, or container overflow margin to accommodate full "
                        "motion amplitude without reducing movement intensity."
                    ),
                },
                pixels=worst_clip_pts,
                ctx={"time": worst_clip_t, "mode": "frame", "layer": layer.id},
            )

    # 4d. Cycle continuity, ended child timelines, empty/immobile layers, delay sufficiency & phase drift
    if playback != "static" and has_motion_decl:
        for layer in layers:
            motion = layer.spec.get("motion")
            if not isinstance(motion, dict):
                continue
            is_hold = bool(layer.spec.get("intentional_hold") or layer.spec.get("allow_static") or playback == "hold")
            dur = float(motion.get("duration", 0.0))
            kfs = motion.get("keyframes") or []
            if (dur <= 0.0 or len(kfs) < 2) and not is_hold:
                add_defect(
                    {
                        "code": "empty_motion_timeline",
                        "layer": layer.id,
                        "duration": dur,
                        "keyframe_count": len(kfs),
                        "detail": (
                            f"Layer {layer.id!r} declares a motion timeline with duration={dur}s and "
                            f"{len(kfs)} keyframe(s); cannot certify animated cycles."
                        ),
                        "remediation": (
                            "Provide at least two valid keyframes and positive duration, remove 'motion' for "
                            "static-only checks, or mark intentional_hold=true."
                        ),
                    },
                    ctx={"time": 0.0, "mode": "frame", "layer": layer.id},
                )
                continue

            if not is_hold and dur > 0.0 and len(kfs) >= 2:
                delay = max(0.0, float(motion.get("delay", 0.0)))
                active_ts = [t for t in sample_times if t >= delay - 1e-6]
                if active_ts:
                    base_pose = eval_motion(motion, active_ts[0])
                    max_delta = 0.0
                    for t in active_ts[1:]:
                        cur_pose = eval_motion(motion, t)
                        delta = max(
                            abs(cur_pose["tx"] - base_pose["tx"]),
                            abs(cur_pose["ty"] - base_pose["ty"]),
                            abs(cur_pose["rotate"] - base_pose["rotate"]),
                            abs(cur_pose["sx"] - base_pose["sx"]) * 100.0,
                            abs(cur_pose["sy"] - base_pose["sy"]) * 100.0,
                        )
                        if delta > max_delta:
                            max_delta = delta
                    if max_delta < 1e-4:
                        add_defect(
                            {
                                "code": "immobile_motion_layer",
                                "layer": layer.id,
                                "max_pose_delta": round(max_delta, 6),
                                "detail": (
                                    f"Layer {layer.id!r} declares an animated timeline but remained immobile "
                                    f"across {len(active_ts)} active samples."
                                ),
                                "remediation": (
                                    "Fix keyframe values so the layer animates as intended, or mark "
                                    "intentional_hold=true / playback='static' if stillness is deliberate."
                                ),
                            },
                            ctx={"time": active_ts[0], "mode": "frame", "layer": layer.id},
                        )

    if playback == "continuous" and has_motion_decl and cycles > 0:
        non_hold_animated = [
            l for l in layers
            if isinstance(l.spec.get("motion"), dict)
            and not (l.spec.get("intentional_hold") or l.spec.get("allow_static"))
        ]
        if non_hold_animated and observed_cycles < cycles:
            add_defect(
                {
                    "code": "insufficient_temporal_evidence",
                    "required_cycles": cycles,
                    "observed_cycles": observed_cycles,
                    "observed_end_time": round(observed_end_t, 4),
                    "detail": (
                        f"Only {observed_cycles} complete post-delay cycle(s) were sampled within "
                        f"t=[0, {observed_end_t:.3f}s]; continuous validation requires {cycles} cycles."
                    ),
                    "remediation": (
                        "Extend the observation window past layer delays to sample at least "
                        f"{cycles} complete cycles for every animated layer."
                    ),
                },
                ctx={"time": observed_end_t, "mode": "frame"},
            )

    if playback == "continuous" and cycle_period > 0.0:
        eps = max(1e-4, cycle_period * 1e-4)
        for layer in layers:
            motion = layer.spec.get("motion")
            if not isinstance(motion, dict) or float(motion.get("duration", 0.0)) <= 0.0 or len(motion.get("keyframes") or []) < 2:
                continue
            dur = float(motion["duration"])
            delay = max(0.0, float(motion.get("delay", 0.0)))
            iters = motion.get("iterations", "infinite")
            if iters != "infinite":
                total_active = delay + float(iters) * dur
                required_end = delay + cycles * dur
                if total_active < min(observed_end_t, required_end) - eps:
                    add_defect(
                        {
                            "code": "ended_child_timeline",
                            "layer": layer.id,
                            "ended_at": round(total_active, 4),
                            "iterations": iters,
                            "detail": (
                                f"Layer {layer.id!r} stops after {iters} iteration(s) at t={total_active:.3f}s "
                                f"during a continuous {cycles}-cycle playback."
                            ),
                            "remediation": "Set continuous layer iterations to 'infinite' or document an explicit one-shot/hold behavior.",
                        },
                        ctx={"time": total_active, "mode": "frame", "layer": layer.id},
                    )
                    continue

            # Check wrap continuity at each own cycle boundary actually reached in the window
            layer_cycles = max(0, int(math.floor((observed_end_t - delay + eps) / dur)))
            for k in range(1, min(layer_cycles, cycles) + 1):
                bt = delay + k * dur
                if bt > observed_end_t + eps:
                    continue
                before = eval_motion(motion, bt - eps)
                after = eval_motion(motion, bt + eps)
                pos_jump = math.hypot(after["tx"] - before["tx"], after["ty"] - before["ty"])
                rot_jump = abs(after["rotate"] - before["rotate"])
                scl_jump = max(abs(after["sx"] - before["sx"]), abs(after["sy"] - before["sy"]))
                if pos_jump > 1.5 or rot_jump > 2.0 or scl_jump > 0.03:
                    add_defect(
                        {
                            "code": "cycle_discontinuity",
                            "layer": layer.id,
                            "boundary_time": round(bt, 4),
                            "cycle": k,
                            "position_jump_px": round(pos_jump, 2),
                            "rotation_jump_deg": round(rot_jump, 2),
                            "scale_jump": round(scl_jump, 3),
                            "detail": (
                                f"Layer {layer.id!r} jumps across cycle {k} boundary at t={bt:.3f}s "
                                f"(pos={pos_jump:.2f}px, rot={rot_jump:.2f}deg, scale={scl_jump:.3f})."
                            ),
                            "remediation": "Match outgoing and incoming loop keyframes (or use direction='alternate') so pose is continuous across repeats.",
                        },
                        ctx={"time": bt, "mode": "frame", "layer": layer.id},
                    )
                    break

            # Check phase drift relative to animated parent across cycles
            if layer.parent is not None and not layer.spec.get("independent_phase"):
                pm = by_id[layer.parent].spec.get("motion")
                if isinstance(pm, dict) and float(pm.get("duration", 0.0)) > 0.0 and len(pm.get("keyframes") or []) >= 2:
                    pdur = float(pm["duration"])
                    ratio = pdur / dur
                    nearest = round(ratio)
                    if nearest == 0 or abs(ratio - nearest) > 0.02:
                        inv_ratio = dur / pdur
                        inv_nearest = round(inv_ratio)
                        if inv_nearest == 0 or abs(inv_ratio - inv_nearest) > 0.02:
                            add_defect(
                                {
                                    "code": "phase_drift",
                                    "layer": layer.id,
                                    "parent": layer.parent,
                                    "layer_duration": dur,
                                    "parent_duration": pdur,
                                    "detail": (
                                        f"Layer {layer.id!r} (duration={dur}s) has non-harmonic period "
                                        f"relative to parent {layer.parent!r} (duration={pdur}s), causing phase drift across cycles."
                                    ),
                                    "remediation": "Align child duration to a harmonic multiple/divisor of its parent's cycle or mark independent_phase=true.",
                                },
                                ctx={"time": extreme_t, "mode": "frame", "layer": layer.id},
                            )

    # 4e. Severe non-uniform scale distortion check
    for layer in layers:
        if layer.spec.get("allow_squash_stretch"):
            continue
        max_ratio_err = 0.0
        worst_t = 0.0
        for t in sample_times:
            m = world_by_t[t][layer.id]
            sx = math.hypot(m[0], m[3])
            sy = math.hypot(m[1], m[4])
            if sx > 1e-6 and sy > 1e-6:
                err = abs((sx / sy) - 1.0)
                if err > max_ratio_err:
                    max_ratio_err = err
                    worst_t = t
        if max_ratio_err > 0.35:
            add_defect(
                {
                    "code": "excessive_distortion",
                    "layer": layer.id,
                    "aspect_distortion": round(max_ratio_err, 3),
                    "worst_time": round(worst_t, 4),
                    "detail": (
                        f"Layer {layer.id!r} undergoes severe non-uniform proportion distortion "
                        f"({max_ratio_err:.2f}) at t={worst_t:.3f}s."
                    ),
                    "remediation": "Preserve uniform scale across nested transforms or mark allow_squash_stretch=true if intentional.",
                },
                ctx={"time": worst_t, "mode": "frame", "layer": layer.id},
            )

    # ------------------------------------------------------------------
    # 5. Enlarged visual inspection artifacts (only when --zoom-dir given)
    # ------------------------------------------------------------------
    artifacts: list[str] = []
    if zoom_dir is not None:
        zoom_dir.mkdir(parents=True, exist_ok=True)
        z = max(2, min(16, int(zoom_factor)))

        def render_scene(t: float, only_roles: set[str] | None = None, only_layer: str | None = None) -> ImageRGBA:
            bg = make_checkerboard(cw, ch)
            mats = world_by_t.get(t) or _world_matrices(layers, t)
            for l in layers:
                if only_layer is not None and l.id != only_layer:
                    continue
                if only_roles is not None and l.role not in only_roles:
                    continue
                clip_raw = l.spec.get("clip")
                crect = (float(clip_raw[0]), float(clip_raw[1]), float(clip_raw[2]), float(clip_raw[3])) if clip_raw else None
                composite_warped(bg, l.canvas_image, mats[l.id], clip_rect=crect)
            return bg

        def crop_and_zoom(scene: ImageRGBA, bbox: list[int], margin: int = 8) -> tuple[ImageRGBA, int, int]:
            x0 = max(0, bbox[0] - margin)
            y0 = max(0, bbox[1] - margin)
            x1 = min(cw, bbox[2] + margin)
            y1 = min(ch, bbox[3] + margin)
            if x1 <= x0 or y1 <= y0:
                x0, y0, x1, y1 = 0, 0, cw, ch
            sub = ImageRGBA.blank(x1 - x0, y1 - y0)
            for ry in range(y1 - y0):
                si = ((y0 + ry) * cw + x0) * 4
                di = ry * (x1 - x0) * 4
                sub.data[di : di + (x1 - x0) * 4] = scene.data[si : si + (x1 - x0) * 4]
            return sub, x0, y0

        exposed_path = zoom_dir / "00_exposed_base.png"
        write_png(exposed_path, render_scene(0.0, only_roles={"static"}))
        artifacts.append(str(exposed_path))

        rest_path = zoom_dir / "01_rest_composite.png"
        write_png(rest_path, render_scene(0.0))
        artifacts.append(str(rest_path))

        extreme_path = zoom_dir / "02_extreme_composite.png"
        write_png(extreme_path, render_scene(extreme_t))
        artifacts.append(str(extreme_path))

        # Per-defect enlarged diagnostic crops
        for idx, defect in enumerate(defects):
            bbox = defect.get("bbox")
            if not bbox:
                continue
            ctx = defect_context.get(idx, {})
            mode = ctx.get("mode", "rest")
            t_val = float(ctx.get("time", 0.0))
            if mode == "exposed_base":
                scene = render_scene(0.0, only_roles={"static"})
            elif mode == "layer" and ctx.get("layer"):
                scene = render_scene(0.0, only_layer=ctx["layer"])
            else:
                scene = render_scene(t_val)
            crop, ox, oy = crop_and_zoom(scene, bbox, margin=8)
            for px, py in highlight_pixels_by_defect.get(idx, []):
                blend_over(crop, 255, 48, 48, 170, px - ox, py - oy)
            draw_rect_outline(crop, bbox, (255, 64, 160, 255), ox=ox, oy=oy)
            if "parent_anchor" in ctx:
                draw_crosshair(crop, ctx["parent_anchor"][0], ctx["parent_anchor"][1], (0, 230, 255, 255), ox=ox, oy=oy)
            if "child_anchor" in ctx:
                draw_crosshair(crop, ctx["child_anchor"][0], ctx["child_anchor"][1], (255, 230, 0, 255), ox=ox, oy=oy)
            zoomed = upscale_nearest(crop, z)
            out_path = zoom_dir / f"defect_{idx:02d}_{defect['code']}_{defect.get('layer', 'asset')}_zoom{z}x.png"
            write_png(out_path, zoomed)
            defect["zoom_crop"] = str(out_path)
            artifacts.append(str(out_path))

        # Side-by-side rest vs extreme enlarged crop for every articulated joint
        for layer in layers:
            if layer.parent is None:
                continue
            wt = joint_worst_t.get(layer.id, extreme_t)
            rest_scene = render_scene(0.0)
            ext_scene = render_scene(wt)
            mats_ext = world_by_t.get(wt) or _world_matrices(layers, wt)
            pw_ext = mat_apply(mats_ext[layer.parent], *layer.parent_attachment)
            cw_ext = mat_apply(mats_ext[layer.id], *layer.child_attachment)
            r = int(math.ceil(layer.joint_radius)) + 6
            rest_box = [
                int(round(layer.parent_attachment[0])) - r,
                int(round(layer.parent_attachment[1])) - r,
                int(round(layer.parent_attachment[0])) + r,
                int(round(layer.parent_attachment[1])) + r,
            ]
            ext_box = [
                int(math.floor(min(pw_ext[0], cw_ext[0]))) - r,
                int(math.floor(min(pw_ext[1], cw_ext[1]))) - r,
                int(math.ceil(max(pw_ext[0], cw_ext[0]))) + r,
                int(math.ceil(max(pw_ext[1], cw_ext[1]))) + r,
            ]
            rc, rox, roy = crop_and_zoom(rest_scene, rest_box, margin=4)
            draw_crosshair(rc, layer.parent_attachment[0], layer.parent_attachment[1], (0, 230, 255, 255), ox=rox, oy=roy)
            ec, eox, eoy = crop_and_zoom(ext_scene, ext_box, margin=4)
            draw_crosshair(ec, pw_ext[0], pw_ext[1], (0, 230, 255, 255), ox=eox, oy=eoy)
            draw_crosshair(ec, cw_ext[0], cw_ext[1], (255, 230, 0, 255), ox=eox, oy=eoy)
            sheet = hstack(upscale_nearest(rc, z), upscale_nearest(ec, z), gap=z)
            out_path = zoom_dir / f"joint_{layer.id}_rest_vs_extreme_zoom{z}x.png"
            write_png(out_path, sheet)
            artifacts.append(str(out_path))

    has_temporal_defects = len(defects) > temporal_defect_start
    if playback == "static":
        motion_evaluated = True
        evaluation_scope = "static_verified"
        temporal_status = "failed" if has_temporal_defects else "static_verified"
        temporal_notice = "Static pose verified; continuous decorative motion is intentionally inactive."
    elif not has_motion_decl:
        motion_evaluated = False
        evaluation_scope = "static_only"
        temporal_status = "not_evaluated"
        temporal_notice = (
            "Static layer integrity checked; no animation timelines were provided, so motion playback was not evaluated."
        )
    else:
        motion_evaluated = True
        evaluation_scope = "static_and_motion"
        if has_temporal_defects:
            temporal_status = "failed"
            temporal_notice = "Temporal or articulation defects were detected during playback evaluation."
        elif playback == "one-shot":
            temporal_status = "one_shot_verified"
            temporal_notice = f"One-shot animation verified through completion ({observed_cycles} iteration(s))."
        elif playback == "hold" or all(
            l.spec.get("intentional_hold") or l.spec.get("allow_static")
            for l in layers
            if isinstance(l.spec.get("motion"), dict)
        ):
            temporal_status = "hold_verified"
            temporal_notice = "Intentional hold behavior verified across sampled timestamps."
        else:
            temporal_status = "verified"
            temporal_notice = (
                f"Continuous motion verified across {observed_cycles} post-delay cycle(s) "
                f"(t=[0, {observed_end_t:.3f}s])."
            )

    return {
        "passed": len(defects) == 0,
        "canvas": [cw, ch],
        "playback": playback,
        "motion_evaluated": motion_evaluated,
        "evaluation_scope": evaluation_scope,
        "temporal_status": temporal_status,
        "temporal_notice": temporal_notice,
        "cycles_checked": observed_cycles if (motion_evaluated and playback != "static") else 0,
        "observed_end_time": round(observed_end_t, 4),
        "timestamps_sampled": len(sample_times),
        "extreme_time": round(extreme_t, 4),
        "layers_checked": len(layers),
        "defect_count": len(defects),
        "defects": defects,
        "decorative_elements": decorative_summary,
        "inspection_artifacts": artifacts,
    }


def _build_quick_manifest(args: argparse.Namespace) -> dict[str, Any]:
    layers: list[dict[str, Any]] = []
    masks: dict[str, str] = {}
    for item in args.mask or []:
        if "=" not in item:
            raise ValueError(f"--mask expects LAYER_ID=PATH, got {item!r}")
        k, v = item.split("=", 1)
        masks[k] = v

    for i, path in enumerate(args.base or []):
        lid = Path(path).stem if len(args.base) > 1 else "base"
        entry: dict[str, Any] = {"id": lid, "role": "static", "image": str(path)}
        if lid in masks:
            entry["mask"] = masks[lid]
        layers.append(entry)

    for i, path in enumerate(args.moving or []):
        lid = Path(path).stem
        entry = {"id": lid, "role": "articulated", "image": str(path)}
        if lid in masks:
            entry["mask"] = masks[lid]
        layers.append(entry)

    for i, path in enumerate(args.decorative or []):
        lid = Path(path).stem
        layers.append({"id": lid, "role": "decorative", "image": str(path)})

    if not layers:
        raise ValueError("Provide a manifest JSON file or --base / --moving / --decorative PNG paths")
    manifest: dict[str, Any] = {"layers": layers}
    if args.reference:
        manifest["reference"] = str(args.reference)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", nargs="?", type=Path, help="JSON rig/layer manifest")
    parser.add_argument("--base", action="append", type=Path, help="Static base layer PNG (quick mode)")
    parser.add_argument("--moving", action="append", type=Path, help="Articulated moving layer PNG (quick mode)")
    parser.add_argument("--decorative", action="append", type=Path, help="Intentional decorative layer PNG (quick mode)")
    parser.add_argument("--reference", type=Path, help="Optional uncut reference PNG (quick mode)")
    parser.add_argument("--mask", action="append", help="Optional LAYER_ID=MASK_PNG pair (quick mode)")
    parser.add_argument("--cycles", type=int, help="Number of complete motion cycles to sample (default: 3)")
    parser.add_argument("--samples", type=int, help="Sub-samples per keyframe interval (default: 8)")
    parser.add_argument("--max-time", type=float, help="Optional maximum observation window in seconds")
    parser.add_argument("--zoom-dir", type=Path, help="Optional output directory for enlarged inspection PNGs")
    parser.add_argument("--zoom", type=int, default=6, help="Magnification factor for zoom crops (default: 6)")
    args = parser.parse_args(argv)

    try:
        if args.manifest is not None:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            base_dir = args.manifest.parent
        else:
            manifest = _build_quick_manifest(args)
            base_dir = Path.cwd()
        report = validate_manifest(
            manifest,
            base_dir,
            cycles_override=args.cycles,
            samples_override=args.samples,
            max_time_override=args.max_time,
            zoom_dir=args.zoom_dir,
            zoom_factor=args.zoom,
        )
    except (OSError, ValueError, json.JSONDecodeError, zlib.error, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
