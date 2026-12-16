"""Resolve visual-identity YAML inputs to candidate colors without editing a project."""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ASSETS = Path(__file__).resolve().parents[1] / "assets"
BRAND = {"primary", "primary_dark", "primary_soft", "primary_deep"}
PAIR = {"light", "dark"}
CHOICES = {
    "mode": {"audit", "preview", "apply"},
    "scope": {"all", "frontend", "auth", "branding"},
    "themes": {"light", "dark", "both"},
    "accent-mode": {"preserve", "monochrome", "subtle", "expressive"},
}
FIELDS = set(CHOICES) | {"palette", "preserve-layout", "accent-palette", "color-overrides"}


class Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key, _ in node.value:
            name = self.construct_object(key)
            if not isinstance(name, str) or not name.strip() or name != name.strip() or name in seen:
                raise ValueError(f"Invalid or duplicate key {name!r} on line {key.start_mark.line + 1}")
            seen.add(name)
        return super().construct_mapping(node, deep)


def load(text):
    return yaml.load(text, Loader=Loader)


def mapping(value, field, allowed=None):
    if not isinstance(value, dict) or (allowed is not None and set(value) - allowed):
        raise ValueError(f"{field}: expected a mapping with supported keys")
    return value


def colors(values, keys, field):
    if set(mapping(values, field)) != keys:
        raise ValueError(f"{field}: expected {sorted(keys)}")
    for key, value in values.items():
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError(f"{field}.{key}: expected #RRGGBB")
    return values


def catalog(name, accents=False):
    path = ASSETS / ("accent-palettes.yaml" if accents else "palettes.yaml")
    data = mapping(load(path.read_text(encoding="utf-8")), path.name)
    if accents:
        if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise ValueError(f"{path.name}: unsupported schema_version")
        data = mapping(data.get("palettes"), "palettes")
    if not isinstance(name, str) or name not in data:
        raise ValueError(f"{path.name}: unknown preset {name!r}")
    if accents:
        return mapping(mapping(data[name], name).get("colors"), name + ".colors")
    return data[name]


def accent_colors(spec):
    if isinstance(spec, str):
        spec = {"preset": spec}
    mapping(spec, "accent-palette", {"preset", "colors"})
    base = catalog(spec["preset"], True) if "preset" in spec else {}
    changes = mapping(spec.get("colors", {}), "accent-palette.colors")
    if not base and not changes:
        raise ValueError("accent-palette: provide a preset or at least one pair")
    result = {}
    for key in dict.fromkeys([*base, *changes]):
        if not re.fullmatch(r"accent-[1-9][0-9]*", key) or (base and key not in base):
            raise ValueError(f"accent-palette: invalid slot {key!r}")
        original = colors(base[key], PAIR, key) if key in base else {}
        patch = mapping(changes.get(key, {}), key, PAIR)
        if key in changes and not patch:
            raise ValueError(f"{key}: empty patch")
        result[key] = colors({**original, **patch}, PAIR, key)
    return result


def layer(data, project=False):
    allowed = (FIELDS - {"mode"}) | {"schema_version"} if project else FIELDS
    values = dict(mapping(data, "project" if project else "invocation", allowed))
    if project:
        version = values.pop("schema_version", None)
        if type(version) is not int or version != 1:
            raise ValueError("project: expected schema_version 1")
    for field, choices in CHOICES.items():
        if field in values and (not isinstance(values[field], str) or values[field] not in choices):
            raise ValueError(f"{field}: expected one of {sorted(choices)}")
    if "preserve-layout" in values and type(values["preserve-layout"]) is not bool:
        raise ValueError("preserve-layout: expected a boolean")
    if "palette" in values:
        brand = values["palette"]
        values["palette"] = colors(catalog(brand) if isinstance(brand, str) else brand, BRAND, "palette")
    if "accent-palette" in values:
        values["accent-palette"] = accent_colors(values["accent-palette"])
    for target, spec in mapping(values.get("color-overrides", {}), "color-overrides").items():
        mapping(spec, target, PAIR | {"accent"})
        if "accent" in spec and not isinstance(spec["accent"], str):
            raise ValueError(f"{target}.accent: expected a slot identifier")
        literal = {k: v for k, v in spec.items() if k in PAIR}
        colors(literal, set(literal) if "accent" in spec else PAIR, target)
    return values


def resolve(invocation, project=None):
    saved = {} if project is None else layer(project, project=True)
    given = layer(invocation)
    result = {"mode": "audit", "themes": "both", "preserve-layout": True,
              "accent-mode": "preserve", **saved, **given}
    if result["mode"] == "audit":
        result.setdefault("scope", "all")
    targets = dict(saved.get("color-overrides", {}))
    if given.get("color-overrides") == {}:
        targets.clear()
    targets.update(given.get("color-overrides", {}))
    selected = result.get("accent-palette", {})
    resolved = {}
    for target, spec in targets.items():
        pair = {}
        if "accent" in spec:
            key = spec["accent"]
            if key not in selected:
                raise ValueError(f"{target}.accent: unknown reference {key!r}")
            pair = selected[key]
        resolved[target] = {k: spec.get(k, pair.get(k)) for k in ("light", "dark")
                            if result["themes"] in ("both", k)}
    result["color-overrides"] = resolved
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("invocation", nargs="?", type=Path, help="YAML request, defaults to stdin")
    parser.add_argument("--project", type=Path, help="optional versioned identity YAML")
    args = parser.parse_args()
    try:
        request = load(args.invocation.read_text(encoding="utf-8") if args.invocation else sys.stdin.read())
        saved = load(args.project.read_text(encoding="utf-8")) if args.project else None
        if args.project and saved is None:
            raise ValueError("project: empty configuration")
        print(json.dumps(resolve(request, saved), indent=2))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
