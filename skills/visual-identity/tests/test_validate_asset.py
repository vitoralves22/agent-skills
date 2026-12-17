"""Generic tests for animated asset integrity validation (stdlib only).

From the skill directory, run:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_asset as va  # noqa: E402


RGBA = tuple[int, int, int, int]
COL_BASE: RGBA = (46, 92, 114, 255)
COL_ARM: RGBA = (210, 138, 62, 255)
COL_TIP: RGBA = (140, 206, 178, 255)
COL_SPARK: RGBA = (255, 232, 128, 255)
COL_MASK: RGBA = (255, 255, 255, 255)


def fill_rect(img: va.ImageRGBA, x0: int, y0: int, x1: int, y1: int, rgba: RGBA) -> None:
    for y in range(max(0, y0), min(img.height, y1)):
        for x in range(max(0, x0), min(img.width, x1)):
            img.set_rgba(x, y, *rgba)


def fill_disk(img: va.ImageRGBA, cx: float, cy: float, radius: float, rgba: RGBA) -> None:
    r2 = radius * radius
    x0 = max(0, int(math.floor(cx - radius - 1)))
    x1 = min(img.width, int(math.ceil(cx + radius + 1)))
    y0 = max(0, int(math.floor(cy - radius - 1)))
    y1 = min(img.height, int(math.ceil(cy + radius + 1)))
    for y in range(y0, y1):
        dy = (y + 0.5) - cy
        for x in range(x0, x1):
            dx = (x + 0.5) - cx
            if dx * dx + dy * dy <= r2:
                img.set_rgba(x, y, *rgba)


def composite_rest(width: int, height: int, images: list[va.ImageRGBA]) -> va.ImageRGBA:
    out = va.ImageRGBA.blank(width, height)
    for img in images:
        for y in range(min(height, img.height)):
            for x in range(min(width, img.width)):
                r, g, b, a = img.get_rgba(x, y)
                if a > 0:
                    va.blend_over(out, r, g, b, a, x, y)
    return out


def build_valid_rig(tmp: Path, *, with_decorative: bool = False, with_masks: bool = False) -> tuple[dict, dict[str, Path]]:
    """Build a clean, generic 3-level articulated linkage on a 128x128 canvas.

    Hierarchy:
      base (static): central block [24..56, 48..80]
      primary_arm (articulated, parent=base): hinged at (54, 64), extends [48..88, 58..70]
      secondary_tip (articulated, parent=primary_arm): hinged at (86, 64), extends [81..104, 60..68]
      sparkles (optional decorative): 4 floating disconnected accents
    """
    w, h = 128, 128

    base = va.ImageRGBA.blank(w, h)
    fill_rect(base, 24, 48, 56, 80, COL_BASE)

    arm = va.ImageRGBA.blank(w, h)
    fill_rect(arm, 50, 58, 88, 70, COL_ARM)
    fill_disk(arm, 54, 64, 6.0, COL_ARM)  # Overlap behind base hinge
    fill_disk(arm, 86, 64, 5.5, COL_ARM)  # Rounded elbow

    tip = va.ImageRGBA.blank(w, h)
    fill_rect(tip, 84, 60, 104, 68, COL_TIP)
    fill_disk(tip, 86, 64, 4.5, COL_TIP)  # Overlap behind elbow hinge

    paths: dict[str, Path] = {
        "base": tmp / "base.png",
        "primary_arm": tmp / "primary_arm.png",
        "secondary_tip": tmp / "secondary_tip.png",
        "reference": tmp / "reference.png",
    }
    va.write_png(paths["base"], base)
    va.write_png(paths["primary_arm"], arm)
    va.write_png(paths["secondary_tip"], tip)

    rest_layers = [base, arm, tip]

    layers = [
        {"id": "base", "role": "static", "image": "base.png"},
        {
            "id": "primary_arm",
            "role": "articulated",
            "image": "primary_arm.png",
            "parent": "base",
            "inherit_transform": True,
            "pivot": [54, 64],
            "attachment": [54, 64],
            "joint_radius": 7,
            "motion": {
                "duration": 2.0,
                "iterations": "infinite",
                "direction": "normal",
                "keyframes": [
                    {"t": 0.0, "rotate": 0, "easing": "ease-in-out"},
                    {"t": 0.5, "rotate": -32, "easing": "ease-in-out"},
                    {"t": 1.0, "rotate": 0},
                ],
            },
        },
        {
            "id": "secondary_tip",
            "role": "articulated",
            "image": "secondary_tip.png",
            "parent": "primary_arm",
            "inherit_transform": True,
            "pivot": [86, 64],
            "attachment": [86, 64],
            "joint_radius": 6,
            "motion": {
                "duration": 2.0,
                "iterations": "infinite",
                "direction": "normal",
                "keyframes": [
                    {"t": 0.0, "rotate": 0, "easing": "ease-in-out"},
                    {"t": 0.5, "rotate": -22, "easing": "ease-in-out"},
                    {"t": 1.0, "rotate": 0},
                ],
            },
        },
    ]

    if with_masks:
        arm_mask = va.ImageRGBA.blank(w, h)
        for y in range(h):
            for x in range(w):
                if arm.alpha(x, y) >= 16:
                    arm_mask.set_rgba(x, y, *COL_MASK)
        paths["arm_mask"] = tmp / "primary_arm_mask.png"
        va.write_png(paths["arm_mask"], arm_mask)
        layers[1]["mask"] = "primary_arm_mask.png"

    if with_decorative:
        sparks = va.ImageRGBA.blank(w, h)
        for cx, cy in ((18, 22), (108, 20), (112, 98), (30, 104)):
            fill_disk(sparks, cx, cy, 2.5, COL_SPARK)
        paths["sparkles"] = tmp / "sparkles.png"
        va.write_png(paths["sparkles"], sparks)
        rest_layers.append(sparks)
        layers.append({
            "id": "sparkles",
            "role": "decorative",
            "image": "sparkles.png",
            "motion": {
                "duration": 2.0,
                "iterations": "infinite",
                "keyframes": [
                    {"t": 0.0, "ty": 0, "easing": "ease-in-out"},
                    {"t": 0.5, "ty": -6, "easing": "ease-in-out"},
                    {"t": 1.0, "ty": 0},
                ],
            },
        })

    va.write_png(paths["reference"], composite_rest(w, h, rest_layers))

    manifest = {
        "canvas": [w, h],
        "reference": "reference.png",
        "playback": "continuous",
        "cycles": 3,
        "samples_per_segment": 8,
        "layers": layers,
    }
    return manifest, paths


class AssetIntegrityTests(unittest.TestCase):
    # ------------------------------------------------------------------
    # 1. Duplicate moving fragments in static base & parent layers
    # ------------------------------------------------------------------
    def test_detects_and_allows_fixing_duplicate_fragment_in_static_base(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp)

            # Inject a small duplicated arm fragment onto the static base outside joint overlap
            base = va.read_png(paths["base"])
            fill_rect(base, 72, 60, 80, 66, COL_ARM)
            va.write_png(paths["base"], base)

            bad = va.validate_manifest(manifest, tmp, zoom_dir=tmp / "zoom_bad")
            self.assertFalse(bad["passed"])
            codes = {d["code"] for d in bad["defects"]}
            self.assertIn("base_residual", codes)
            res = [d for d in bad["defects"] if d["code"] == "base_residual"][0]
            self.assertEqual(res["layer"], "base")
            self.assertEqual(res["moving_layer"], "primary_arm")
            self.assertEqual(res["bbox"], [72, 60, 80, 66])
            self.assertTrue(Path(res["zoom_crop"]).is_file())

            # Repair: erase the residual pixels from static base without reducing motion
            fill_rect(base, 72, 60, 80, 66, (0, 0, 0, 0))
            va.write_png(paths["base"], base)

            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    def test_detects_semi_transparent_fringe_and_parent_residual(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp)

            # Faint cutout fringe left on static base under primary_arm (connected to base edge)
            base = va.read_png(paths["base"])
            fill_rect(base, 54, 59, 66, 61, (205, 134, 65, 96))
            va.write_png(paths["base"], base)

            # Duplicate child tip pixels left on articulated parent primary_arm outside elbow overlap
            arm = va.read_png(paths["primary_arm"])
            fill_rect(arm, 95, 62, 101, 66, COL_TIP)
            va.write_png(paths["primary_arm"], arm)

            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            res_layers = {(d["layer"], d["moving_layer"]) for d in bad["defects"] if d["code"] == "base_residual"}
            self.assertIn(("base", "primary_arm"), res_layers)
            self.assertIn(("primary_arm", "secondary_tip"), res_layers)

            # Repair both layers cleanly
            fixed_manifest, _ = build_valid_rig(tmp)
            self.assertTrue(va.validate_manifest(fixed_manifest, tmp)["passed"])

    # ------------------------------------------------------------------
    # 2. Small detached extremities & stray structural specks
    # ------------------------------------------------------------------
    def test_detects_small_detached_extremity_and_stray_speck(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp)

            # Detach a tiny 4x3 extremity tip with a 2px gap on secondary_tip
            tip = va.read_png(paths["secondary_tip"])
            fill_rect(tip, 100, 60, 104, 68, (0, 0, 0, 0))
            fill_rect(tip, 102, 62, 106, 65, COL_TIP)  # 12 px detached extremity
            # Also leave a 2-pixel stray cutout speck on primary_arm
            arm = va.read_png(paths["primary_arm"])
            arm.set_rgba(70, 44, *COL_ARM)
            arm.set_rgba(71, 44, *COL_ARM)
            va.write_png(paths["secondary_tip"], tip)
            va.write_png(paths["primary_arm"], arm)
            # Update reference so only detached_component is under test
            va.write_png(paths["reference"], composite_rest(128, 128, [va.read_png(paths["base"]), arm, tip]))

            bad = va.validate_manifest(manifest, tmp, zoom_dir=tmp / "zoom_detached")
            self.assertFalse(bad["passed"])
            detached = {d["layer"]: d for d in bad["defects"] if d["code"] == "detached_component"}
            self.assertIn("secondary_tip", detached)
            self.assertEqual(detached["secondary_tip"]["pixel_count"], 12)
            self.assertEqual(detached["secondary_tip"]["bbox"], [102, 62, 106, 65])
            self.assertIn("primary_arm", detached)
            self.assertEqual(detached["primary_arm"]["pixel_count"], 2)

            # Repair: reconnect the extremity and remove the 2px stray speck
            fill_rect(tip, 99, 62, 103, 65, COL_TIP)
            arm.set_rgba(70, 44, 0, 0, 0, 0)
            arm.set_rgba(71, 44, 0, 0, 0, 0)
            va.write_png(paths["secondary_tip"], tip)
            va.write_png(paths["primary_arm"], arm)
            va.write_png(paths["reference"], composite_rest(128, 128, [va.read_png(paths["base"]), arm, tip]))

            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    # ------------------------------------------------------------------
    # 3. Incomplete masks, mask leakage & dynamic clipping at extrema
    # ------------------------------------------------------------------
    def test_detects_incomplete_mask_leakage_and_missing_silhouette(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp, with_masks=True)

            # Case A: mask_mode="verify" — shrink mask so arm leaks outside mask
            mask = va.read_png(paths["arm_mask"])
            fill_rect(mask, 78, 56, 94, 72, (0, 0, 0, 0))
            va.write_png(paths["arm_mask"], mask)

            bad_leak = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad_leak["passed"])
            self.assertIn("mask_leakage", {d["code"] for d in bad_leak["defects"]})

            # Case B: mask_mode="apply" — incomplete mask slices off arm tip leaving uncovered silhouette
            manifest["layers"][1]["mask_mode"] = "apply"
            bad_apply = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad_apply["passed"])
            self.assertIn("mask_incomplete", {d["code"] for d in bad_apply["defects"]})

            # Repair: restore complete mask matching the full arm silhouette
            fixed_manifest, _ = build_valid_rig(tmp, with_masks=True)
            fixed_manifest["layers"][1]["mask_mode"] = "apply"
            fixed = va.validate_manifest(fixed_manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    def test_detects_dynamic_mask_clipping_at_extreme_amplitude(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)

            # Tight clip box fits rest pose (y in 60..68) but slices rotating tip at peak (t=0.5)
            manifest["layers"][2]["clip"] = [40, 48, 112, 84]

            bad = va.validate_manifest(manifest, tmp, zoom_dir=tmp / "zoom_clip")
            self.assertFalse(bad["passed"])
            clips = [d for d in bad["defects"] if d["code"] == "dynamic_clipping"]
            self.assertEqual(len(clips), 1)
            self.assertEqual(clips[0]["layer"], "secondary_tip")
            self.assertGreater(clips[0]["clipped_boundary_pixels"], 0)
            self.assertTrue(Path(clips[0]["zoom_crop"]).is_file())

            # Repair: expand clip bounds without lowering motion intensity (-32 deg + -22 deg preserved)
            manifest["layers"][2]["clip"] = [0, 0, 128, 128]
            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    # ------------------------------------------------------------------
    # 4. Articulation failures during motion
    # ------------------------------------------------------------------
    def test_detects_unparented_extremity_detachment_and_fixes_via_hierarchy(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)

            # Break hierarchy: secondary_tip moves as an unparented sibling instead of inheriting primary_arm
            manifest["layers"][2]["inherit_transform"] = False

            bad = va.validate_manifest(manifest, tmp, zoom_dir=tmp / "zoom_detach")
            self.assertFalse(bad["passed"])
            det = [d for d in bad["defects"] if d["code"] == "joint_detachment"]
            self.assertEqual(len(det), 1)
            self.assertEqual(det[0]["layer"], "secondary_tip")
            self.assertEqual(det[0]["parent"], "primary_arm")
            self.assertGreater(det[0]["max_gap_px"], 10.0)
            self.assertFalse(det[0]["inherit_transform"])

            # Repair: nest under parent transform preserving exact expressive motion
            manifest["layers"][2]["inherit_transform"] = True
            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    def test_detects_mid_keyframe_arc_chord_detachment(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)

            # Parent rotates -60 deg linearly; sibling linearly translates to match exact endpoint at t=0.5!
            # Endpoints (t=0 and t=0.5) align perfectly, but midpoint t=0.25 detaches along the arc-chord gap.
            rad = math.radians(-60.0)
            dx = 86.0 - 54.0
            end_x = 54.0 + dx * math.cos(rad)
            end_y = 64.0 + dx * math.sin(rad)
            manifest["layers"][1]["motion"] = {
                "duration": 2.0,
                "keyframes": [
                    {"t": 0.0, "rotate": 0},
                    {"t": 0.5, "rotate": -60},
                    {"t": 1.0, "rotate": 0},
                ],
            }
            manifest["layers"][2]["inherit_transform"] = False
            manifest["layers"][2]["motion"] = {
                "duration": 2.0,
                "keyframes": [
                    {"t": 0.0, "tx": 0, "ty": 0, "rotate": 0},
                    {"t": 0.5, "tx": end_x - 86.0, "ty": end_y - 64.0, "rotate": -60},
                    {"t": 1.0, "tx": 0, "ty": 0, "rotate": 0},
                ],
            }

            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            det = [d for d in bad["defects"] if d["code"] == "joint_detachment"]
            self.assertEqual(len(det), 1)
            self.assertGreater(det[0]["max_gap_px"], 3.0)
            # Detachment peaks mid-segment (~0.5s in a 2.0s cycle, i.e. phase 0.25), NOT at 0.0 or 1.0s!
            self.assertAlmostEqual(det[0]["worst_time"] % 1.0, 0.5, delta=0.15)

            # Repair: use true hierarchical transform inheritance
            manifest["layers"][2]["inherit_transform"] = True
            manifest["layers"][2]["motion"] = {
                "duration": 2.0,
                "keyframes": [
                    {"t": 0.0, "rotate": 0},
                    {"t": 0.5, "rotate": -20},
                    {"t": 1.0, "rotate": 0},
                ],
            }
            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    def test_detects_raster_joint_contact_loss_from_insufficient_overlap(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp)

            # Rest pose is connected (arm ends at x=86, tip starts at x=86 -> 1px touching butt joint),
            # but pivot is offset vertically at (86, 56) with zero overlap behind the seam, so rotating
            # at peak amplitude pulls the tip away and opens a visible transparent gap ONLY in motion!
            arm = va.ImageRGBA.blank(128, 128)
            fill_rect(arm, 50, 58, 86, 70, COL_ARM)
            fill_disk(arm, 54, 64, 6.0, COL_ARM)

            tip = va.ImageRGBA.blank(128, 128)
            fill_rect(tip, 86, 62, 104, 68, COL_TIP)

            va.write_png(paths["primary_arm"], arm)
            va.write_png(paths["secondary_tip"], tip)
            va.write_png(paths["reference"], composite_rest(128, 128, [va.read_png(paths["base"]), arm, tip]))
            manifest["layers"][2]["pivot"] = [86, 58]
            manifest["layers"][2]["attachment"] = [86, 58]
            manifest["layers"][2]["motion"]["keyframes"] = [
                {"t": 0.0, "rotate": 0},
                {"t": 0.5, "rotate": -45},
                {"t": 1.0, "rotate": 0},
            ]

            # Confirm rest pose alone has no gap
            rest_gap, _, _ = va._raster_joint_gap(
                va._load_manifest(manifest, tmp)[2][1],
                va._load_manifest(manifest, tmp)[2][2],
                va.mat_identity(),
                va.mat_identity(),
                16,
            )
            self.assertLessEqual(rest_gap, 1.5)

            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            gaps = [d for d in bad["defects"] if d["code"] == "joint_contact_loss"]
            self.assertEqual(len(gaps), 1)
            self.assertGreater(gaps[0]["worst_time"], 0.0)

            # Repair: restore proper rounded overlap behind the centered elbow hinge
            fixed_manifest, _ = build_valid_rig(tmp)
            self.assertTrue(va.validate_manifest(fixed_manifest, tmp)["passed"])

    def test_png_decoder_handles_real_world_filters_and_color_types(self):
        import struct
        import zlib

        def make_png(w: int, h: int, color_type: int, rows_raw: list[bytes], filter_types: list[int],
                     extra_chunks: bytes = b"") -> bytes:
            ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
            bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
            encoded = bytearray()
            prev = bytes(len(rows_raw[0]))
            for row, ft in zip(rows_raw, filter_types):
                encoded.append(ft)
                out = bytearray(len(row))
                for i, val in enumerate(row):
                    a = row[i - bpp] if i >= bpp else 0
                    b = prev[i]
                    c = prev[i - bpp] if i >= bpp else 0
                    if ft == 0:
                        out[i] = val
                    elif ft == 1:
                        out[i] = (val - a) & 0xFF
                    elif ft == 2:
                        out[i] = (val - b) & 0xFF
                    elif ft == 3:
                        out[i] = (val - ((a + b) >> 1)) & 0xFF
                    elif ft == 4:
                        out[i] = (val - va._paeth(a, b, c)) & 0xFF
                encoded.extend(out)
                prev = row
            idat = zlib.compress(bytes(encoded))
            return va.PNG_SIG + va._png_chunk(b"IHDR", ihdr) + extra_chunks + va._png_chunk(b"IDAT", idat) + va._png_chunk(b"IEND", b"")

        with TemporaryDirectory() as td:
            tmp = Path(td)
            # RGBA 4x5 exercising all 5 PNG scanline filters (0..4)
            rows = [
                bytes([10, 20, 30, 255, 40, 50, 60, 200, 70, 80, 90, 128, 100, 110, 120, 0]),
                bytes([15, 25, 35, 255, 45, 55, 65, 255, 75, 85, 95, 255, 105, 115, 125, 255]),
                bytes([200, 150, 100, 180, 180, 120, 60, 90, 50, 40, 30, 255, 10, 20, 30, 64]),
                bytes([0, 0, 0, 0, 255, 255, 255, 255, 128, 64, 32, 200, 12, 34, 56, 255]),
                bytes([99, 88, 77, 255, 66, 55, 44, 150, 33, 22, 11, 50, 250, 240, 230, 255]),
            ]
            p_rgba = tmp / "filtered.png"
            p_rgba.write_bytes(make_png(4, 5, 6, rows, [0, 1, 2, 3, 4]))
            dec = va.read_png(p_rgba)
            self.assertEqual(bytes(dec.data), b"".join(rows))

            # Indexed PNG (PLTE + tRNS)
            plte = va._png_chunk(b"PLTE", bytes([0, 0, 0, 255, 10, 20]))
            trns = va._png_chunk(b"tRNS", bytes([0, 200]))
            p_idx = tmp / "indexed.png"
            p_idx.write_bytes(make_png(2, 1, 3, [bytes([0, 1])], [0], plte + trns))
            dec_idx = va.read_png(p_idx)
            self.assertEqual(dec_idx.get_rgba(0, 0), (0, 0, 0, 0))
            self.assertEqual(dec_idx.get_rgba(1, 0), (255, 10, 20, 200))

    def test_detects_trimmed_coordinate_mismatch_and_pivot_off_geometry(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp)

            # Export secondary_tip as a trimmed 30x20 PNG without declaring 'offset'
            trimmed = va.ImageRGBA.blank(30, 20)
            fill_rect(trimmed, 4, 6, 26, 14, COL_TIP)
            va.write_png(paths["secondary_tip"], trimmed)
            del manifest["reference"]

            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            codes = {d["code"] for d in bad["defects"]}
            self.assertIn("coordinate_mismatch", codes)
            self.assertIn("pivot_off_geometry", codes)

            # Repair: supply explicit canvas offset matching where the trimmed sprite belongs
            manifest["layers"][2]["offset"] = [78, 54]
            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    def test_detects_cycle_discontinuity_ended_child_and_phase_drift(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)

            # primary_arm jumps discontinuously on cycle wrap (ends at -28, restarts at 0)
            manifest["layers"][1]["motion"]["keyframes"] = [
                {"t": 0.0, "rotate": 0},
                {"t": 1.0, "rotate": -28},
            ]
            # secondary_tip ends after 1 iteration during a 3-cycle continuous animation
            manifest["layers"][2]["motion"]["iterations"] = 1

            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            codes = {d["code"] for d in bad["defects"]}
            self.assertIn("cycle_discontinuity", codes)
            self.assertIn("ended_child_timeline", codes)

            # Also test non-harmonic phase drift across cycles
            manifest["layers"][1]["motion"]["direction"] = "alternate"
            manifest["layers"][2]["motion"]["iterations"] = "infinite"
            manifest["layers"][2]["motion"]["duration"] = 1.37
            drift = va.validate_manifest(manifest, tmp)
            self.assertFalse(drift["passed"])
            self.assertIn("phase_drift", {d["code"] for d in drift["defects"]})

            # Repair: harmonic continuous alternate motion on both parts
            manifest["layers"][2]["motion"]["duration"] = 2.0
            fixed = va.validate_manifest(manifest, tmp)
            self.assertTrue(fixed["passed"], fixed["defects"])

    # ------------------------------------------------------------------
    # 5. Legitimate disconnected decorative elements (zero false positives)
    # ------------------------------------------------------------------
    def test_accepts_legitimate_disconnected_decorative_layer_and_regions(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp, with_decorative=True)

            ok = va.validate_manifest(manifest, tmp)
            self.assertTrue(ok["passed"], ok["defects"])
            self.assertEqual(ok["defect_count"], 0)
            self.assertEqual(len(ok["decorative_elements"]), 1)
            self.assertEqual(ok["decorative_elements"][0]["layer"], "sparkles")
            self.assertEqual(ok["decorative_elements"][0]["components"], 4)

            # Add an explicitly registered decorative region on the static base layer
            base = va.read_png(paths["base"])
            fill_disk(base, 20, 32, 2.5, COL_SPARK)
            va.write_png(paths["base"], base)
            va.write_png(
                paths["reference"],
                composite_rest(
                    128,
                    128,
                    [base, va.read_png(paths["primary_arm"]), va.read_png(paths["secondary_tip"]), va.read_png(paths["sparkles"])],
                ),
            )
            manifest["layers"][0]["decorative_regions"] = [[16, 28, 25, 37]]

            ok_region = va.validate_manifest(manifest, tmp)
            self.assertTrue(ok_region["passed"], ok_region["defects"])

            # Adding an UNDECLARED stray speck on the same layer must still fail!
            base.set_rgba(14, 110, *COL_BASE)
            base.set_rgba(15, 110, *COL_BASE)
            va.write_png(paths["base"], base)
            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            self.assertEqual([d["code"] for d in bad["defects"]], ["detached_component"])

    # ------------------------------------------------------------------
    # 6. Valid assets, reconstructed contrasting base, CLI & enlarged crops
    # ------------------------------------------------------------------
    def test_valid_rig_with_reconstructed_contrasting_base_passes(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp, with_decorative=True, with_masks=True)

            # Extend contrasting static torso behind primary_arm (legitimate reconstructed base)
            base = va.read_png(paths["base"])
            fill_rect(base, 56, 52, 74, 76, COL_BASE)
            va.write_png(paths["base"], base)
            va.write_png(
                paths["reference"],
                composite_rest(
                    128,
                    128,
                    [base, va.read_png(paths["primary_arm"]), va.read_png(paths["secondary_tip"]), va.read_png(paths["sparkles"])],
                ),
            )

            report = va.validate_manifest(manifest, tmp, zoom_dir=tmp / "inspect", zoom_factor=5)
            self.assertTrue(report["passed"], report["defects"])
            self.assertEqual(report["cycles_checked"], 3)
            self.assertGreaterEqual(report["timestamps_sampled"], 48)
            # Verify magnified inspection artifacts are valid PNGs with enlarged dimensions
            self.assertTrue((tmp / "inspect" / "00_exposed_base.png").is_file())
            self.assertTrue((tmp / "inspect" / "01_rest_composite.png").is_file())
            self.assertTrue((tmp / "inspect" / "02_extreme_composite.png").is_file())
            joint_sheet = tmp / "inspect" / "joint_secondary_tip_rest_vs_extreme_zoom5x.png"
            self.assertTrue(joint_sheet.is_file())
            decoded = va.read_png(joint_sheet)
            self.assertGreater(decoded.width, 128)
            self.assertGreater(decoded.height, 80)

    def test_cli_read_only_exit_codes_and_quick_mode(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp, with_decorative=True)
            mpath = tmp / "rig.json"
            mpath.write_text(json.dumps(manifest), encoding="utf-8")
            before_files = sorted(p.name for p in tmp.iterdir())

            # Valid manifest -> exit 0, strictly read-only
            cmd = [sys.executable, str(ROOT / "scripts/validate_asset.py"), str(mpath)]
            res_ok = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            self.assertTrue(json.loads(res_ok.stdout)["passed"])
            self.assertEqual(sorted(p.name for p in tmp.iterdir()), before_files)

            # Quick CLI mode on clean layers -> exit 0
            quick_cmd = [
                sys.executable,
                str(ROOT / "scripts/validate_asset.py"),
                "--base",
                str(paths["base"]),
                "--moving",
                str(paths["primary_arm"]),
                "--moving",
                str(paths["secondary_tip"]),
                "--decorative",
                str(paths["sparkles"]),
                "--reference",
                str(paths["reference"]),
            ]
            res_quick = subprocess.run(quick_cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(res_quick.returncode, 0, res_quick.stdout + res_quick.stderr)

            # Defective manifest -> exit 1
            manifest["layers"][2]["inherit_transform"] = False
            mpath.write_text(json.dumps(manifest), encoding="utf-8")
            res_fail = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(res_fail.returncode, 1)
            self.assertFalse(json.loads(res_fail.stdout)["passed"])

            # Invalid input -> exit 2
            res_err = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_asset.py"), str(tmp / "missing.json")],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_err.returncode, 2)

    # ------------------------------------------------------------------
    # 7. Temporal regression tests (v0.7.0 false-positive prevention)
    # ------------------------------------------------------------------
    def test_delayed_layers_count_only_post_delay_cycles_and_flag_gaps(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)
            # Both animated layers have duration=2s and delay=7s.
            manifest["layers"][1]["motion"]["delay"] = 7.0
            manifest["layers"][2]["motion"]["delay"] = 7.0

            # With an observation window ending at 6s, zero post-delay cycles occurred -> must fail!
            short = va.validate_manifest({**manifest, "max_time": 6.0}, tmp)
            self.assertFalse(short["passed"])
            self.assertEqual(short["cycles_checked"], 0)
            self.assertIn("insufficient_temporal_evidence", {d["code"] for d in short["defects"]})

            # With an observation window ending at 9s, only 1 post-delay cycle occurred (not 3) -> must fail!
            partial = va.validate_manifest({**manifest, "max_time": 9.0}, tmp)
            self.assertFalse(partial["passed"])
            self.assertEqual(partial["cycles_checked"], 1)
            self.assertIn("insufficient_temporal_evidence", {d["code"] for d in partial["defects"]})

            # Without an artificial cutoff, sampling extends past delay=7s to observe 3 full cycles (7s..13s)
            # and catches a real post-delay detachment that a 0..6s window would completely miss!
            broken = json.loads(json.dumps(manifest))
            broken["layers"][2]["inherit_transform"] = False
            bad = va.validate_manifest(broken, tmp)
            self.assertFalse(bad["passed"])
            det = [d for d in bad["defects"] if d["code"] == "joint_detachment"]
            self.assertEqual(len(det), 1)
            self.assertGreaterEqual(det[0]["worst_time"], 7.0)

            # A clean delayed rig passes once 3 full cycles after delay=7s are genuinely sampled.
            ok = va.validate_manifest(manifest, tmp)
            self.assertTrue(ok["passed"], ok["defects"])
            self.assertEqual(ok["cycles_checked"], 3)
            self.assertTrue(ok["motion_evaluated"])

    def test_detects_short_delayed_child_spike_at_default_sampling(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, _ = build_valid_rig(tmp)
            # Parent stays at duration=2s; child secondary_tip has duration=1s, delay=0.05s,
            # and a narrow 9px spike peaking at normalized t=0.30 -> real t=0.35s.
            manifest["layers"][2]["motion"] = {
                "duration": 1.0,
                "delay": 0.05,
                "iterations": "infinite",
                "direction": "normal",
                "keyframes": [
                    {"t": 0.0, "tx": 0.0},
                    {"t": 0.29, "tx": 0.0},
                    {"t": 0.30, "tx": 9.0},
                    {"t": 0.31, "tx": 0.0},
                    {"t": 1.0, "tx": 0.0},
                ],
            }

            # Must catch the 9px detachment on default samples_per_segment=8 (no global oversampling).
            bad = va.validate_manifest(manifest, tmp)
            self.assertFalse(bad["passed"])
            det = [d for d in bad["defects"] if d["code"] == "joint_detachment"]
            self.assertEqual(len(det), 1)
            self.assertEqual(det[0]["layer"], "secondary_tip")
            self.assertAlmostEqual(det[0]["max_gap_px"], 9.0, delta=0.25)
            self.assertAlmostEqual(det[0]["worst_time"] % 1.0, 0.35, delta=0.01)

    def test_quick_mode_empty_keyframes_immobile_layers_and_intentional_modes(self):
        with TemporaryDirectory() as td:
            tmp = Path(td)
            manifest, paths = build_valid_rig(tmp, with_decorative=True)

            # 1. Quick mode (no timelines) passes static checks but unambiguously reports motion not evaluated.
            quick_manifest = {
                "reference": "reference.png",
                "layers": [
                    {"id": "base", "role": "static", "image": "base.png"},
                    {"id": "primary_arm", "role": "articulated", "image": "primary_arm.png"},
                    {"id": "secondary_tip", "role": "articulated", "image": "secondary_tip.png"},
                    {"id": "sparkles", "role": "decorative", "image": "sparkles.png"},
                ],
            }
            q_rep = va.validate_manifest(quick_manifest, tmp)
            self.assertTrue(q_rep["passed"], q_rep["defects"])
            self.assertFalse(q_rep["motion_evaluated"])
            self.assertEqual(q_rep["cycles_checked"], 0)
            self.assertEqual(q_rep["temporal_status"], "not_evaluated")
            self.assertIn("not evaluated", q_rep["temporal_notice"].lower())

            # 2. Empty keyframes must NOT pass or claim 3 cycles.
            empty_kf = json.loads(json.dumps(manifest))
            empty_kf["layers"][1]["motion"]["keyframes"] = []
            e_rep = va.validate_manifest(empty_kf, tmp)
            self.assertFalse(e_rep["passed"])
            self.assertIn("empty_motion_timeline", {d["code"] for d in e_rep["defects"]})
            self.assertLess(e_rep["cycles_checked"], 3)

            # 3. Articulated layer whose keyframes produce zero movement must fail unless intentional_hold.
            immobile = json.loads(json.dumps(manifest))
            immobile["layers"][1]["motion"]["keyframes"] = [
                {"t": 0.0, "rotate": 0.0},
                {"t": 0.5, "rotate": 0.0},
                {"t": 1.0, "rotate": 0.0},
            ]
            im_rep = va.validate_manifest(immobile, tmp)
            self.assertFalse(im_rep["passed"])
            self.assertIn("immobile_motion_layer", {d["code"] for d in im_rep["defects"]})

            # 4. Intentional hold preserves passing behavior when explicitly declared.
            immobile["layers"][1]["intentional_hold"] = True
            hold_rep = va.validate_manifest(immobile, tmp)
            self.assertTrue(hold_rep["passed"], hold_rep["defects"])

            # 5. Intentional static playback passes without demanding cycles.
            static_m = json.loads(json.dumps(quick_manifest))
            static_m["playback"] = "static"
            st_rep = va.validate_manifest(static_m, tmp)
            self.assertTrue(st_rep["passed"], st_rep["defects"])
            self.assertEqual(st_rep["cycles_checked"], 0)
            self.assertEqual(st_rep["temporal_status"], "static_verified")

            # 6. Intentional one-shot animation passes after completing its single iteration cleanly.
            oneshot = json.loads(json.dumps(manifest))
            oneshot["playback"] = "one-shot"
            for idx in (1, 2, 3):
                oneshot["layers"][idx]["motion"]["iterations"] = 1
            os_rep = va.validate_manifest(oneshot, tmp)
            self.assertTrue(os_rep["passed"], os_rep["defects"])
            self.assertTrue(os_rep["motion_evaluated"])
            self.assertEqual(os_rep["temporal_status"], "one_shot_verified")
            self.assertEqual(os_rep["cycles_checked"], 1)


if __name__ == "__main__":
    unittest.main()
