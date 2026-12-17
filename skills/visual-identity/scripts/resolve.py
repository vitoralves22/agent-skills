"""Resolve visual-identity YAML settings and optional profile guidance without writing files."""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ASSETS = Path(__file__).resolve().parents[1] / "assets"
BRAND = {"primary", "primary_dark", "primary_soft", "primary_deep"}
PAIR = {"light", "dark"}
UI_FIELDS = {
    "typography", "actions", "cards_and_categories",
    "navigation", "icons", "surfaces_and_forms",
}
PROFILE_CHOICES = {
    "asset-style": {"preserve", "minimalist", "illustrative", "realistic", "luminous",
                    "sculptural", "digital"},
    "asset-color-mode": {"preserve", "natural", "adaptive", "hybrid"},
    "motion-profile": {"preserve", "static", "natural", "cinematic", "luminous"},
    "motion-intensity": {"preserve", "subtle", "moderate", "expressive"},
}
ART_CHOICES = {
    "art-direction": {"preserve", "editorial", "botanical", "luminous", "minimal",
                      "digital", "sculptural"},
    "composition-mode": {"preserve", "enhanced", "immersive"},
    "surface-treatment": {"preserve", "neutral", "tinted", "atmospheric"},
}
IDENTITIES = {"editorial-elegance", "transformation-glow", "botanical-realism", "minimal-realism"}
IDENTITY_FIELDS = set(PROFILE_CHOICES) | set(ART_CHOICES) | {
    "palette", "accent-palette", "accent-mode", "accent-distribution",
}
CHOICES = {
    **PROFILE_CHOICES,
    **ART_CHOICES,
    "identity-profile": IDENTITIES | {"preserve"},
    "mode": {"audit", "preview", "apply"},
    "scope": {"all", "frontend", "auth", "branding"},
    "themes": {"light", "dark", "both"},
    "accent-mode": {"preserve", "monochrome", "subtle", "expressive"},
    "accent-distribution": {"auto", "section", "categorical"},
}
FIELDS = set(CHOICES) | {"palette", "preserve-layout", "accent-palette", "color-overrides"}

COMPOSITION_FALLBACKS = {
    "enhanced": "Enriquecer a composição dentro das regiões existentes com profundidade controlada, iluminação coerente e espaço negativo legível.",
    "immersive": "Integrar o sujeito ao entorno por camadas coordenadas de profundidade, perspectiva e iluminação dentro dos limites existentes, sem alterar o layout.",
}
SURFACE_FALLBACKS = {
    "neutral": "Manter superfícies funcionais neutras e limpas, reservando contraste e separação para divisórias, tipografia e estados interativos.",
    "tinted": "Derivar superfícies tonais suaves a partir dos tokens elegíveis dentro dos limites de accent-mode, preservando leitura confortável.",
    "atmospheric": "Aplicar gradientes localizados, luz direcional suave ou textura discreta nos destaques, preservando fundos neutros sob leitura e formulários.",
}
PALETTE_ADAPTED_GUIDANCE = (
    "Adaptar a direção visual à paleta efetiva selecionada, preservando hierarquia tipográfica, "
    "superfícies legíveis e contraste acessível nos temas ativos."
)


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
    if not isinstance(value, dict):
        raise ValueError(f"{field}: expected a mapping")
    if allowed is not None and set(value) - allowed:
        raise ValueError(f"{field}: unsupported keys {sorted(set(value) - allowed)}")
    return value


def colors(values, keys, field):
    if set(mapping(values, field)) != keys:
        raise ValueError(f"{field}: expected {sorted(keys)}")
    for key, value in values.items():
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError(f"{field}.{key}: expected #RRGGBB")
    return values


def versioned_catalog(filename, section):
    path = ASSETS / filename
    data = mapping(load(path.read_text(encoding="utf-8")), path.name)
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError(f"{path.name}: unsupported schema_version")
    return mapping(data.get(section), f"{filename}.{section}")


def catalog(name, accents=False):
    path = ASSETS / ("accent-palettes.yaml" if accents else "palettes.yaml")
    data = (versioned_catalog(path.name, "palettes") if accents
            else mapping(load(path.read_text(encoding="utf-8")), path.name))
    if not isinstance(name, str) or name not in data:
        raise ValueError(f"{path.name}: unknown preset {name!r}")
    if accents:
        return mapping(mapping(data[name], name).get("colors"), name + ".colors")
    return data[name]


def _validate_action_colors(raw, field):
    per_theme = mapping(raw, field, PAIR)
    if set(per_theme) != PAIR:
        raise ValueError(f"{field}: expected light and dark")
    for theme, spec in per_theme.items():
        tfield = f"{field}.{theme}"
        item = mapping(spec, tfield, {"fill", "text", "border", "note"})
        color_keys = {"fill", "text"} | ({"border"} if "border" in item else set())
        colors({k: item.get(k) for k in color_keys}, color_keys, tfield)
        if "note" in item and (not isinstance(item["note"], str) or not item["note"].strip()):
            raise ValueError(f"{tfield}.note: expected nonempty text")
    return per_theme


def identity_entry(name):
    filename = "identity-profiles.yaml"
    profiles = versioned_catalog(filename, "profiles")
    field = f"{filename}.profiles.{name}"
    entry = mapping(profiles.get(name), field, {
        "name", "settings", "direction", "palette_guidance", "composition",
        "composition_modes", "surfaces", "surface_treatments", "ui",
        "roles", "theme_guidance", "art_colors", "action_colors",
    })
    settings = mapping(entry.get("settings"), field + ".settings", IDENTITY_FIELDS)
    missing = IDENTITY_FIELDS - set(settings)
    if missing:
        raise ValueError(f"{field}: missing settings {sorted(missing)}")
    for key in ("name", "direction", "composition", "surfaces"):
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            raise ValueError(f"{field}.{key}: expected nonempty text")
    if "palette_guidance" in entry:
        if not isinstance(entry["palette_guidance"], str) or not entry["palette_guidance"].strip():
            raise ValueError(f"{field}.palette_guidance: expected nonempty text")
    for key, allowed in (
        ("composition_modes", ART_CHOICES["composition-mode"] - {"preserve"}),
        ("surface_treatments", ART_CHOICES["surface-treatment"] - {"preserve"}),
    ):
        if key in entry:
            variants = mapping(entry[key], f"{field}.{key}", allowed)
            if not variants or any(not isinstance(v, str) or not v.strip() for v in variants.values()):
                raise ValueError(f"{field}.{key}: expected nonempty guidance")
    if "ui" in entry:
        ui = mapping(entry["ui"], f"{field}.ui", UI_FIELDS)
        missing_ui = UI_FIELDS - set(ui)
        if missing_ui:
            raise ValueError(f"{field}.ui: missing keys {sorted(missing_ui)}")
        if any(not isinstance(v, str) or not v.strip() for v in ui.values()):
            raise ValueError(f"{field}.ui: expected nonempty guidance")
    for key in ("roles", "theme_guidance"):
        guidance = mapping(entry.get(key), f"{field}.{key}")
        if key == "theme_guidance" and set(guidance) != PAIR:
            raise ValueError(f"{field}.{key}: expected light and dark")
        if not guidance or any(not isinstance(v, str) or not v.strip() for v in guidance.values()):
            raise ValueError(f"{field}.{key}: expected nonempty guidance")
    if "art_colors" in entry:
        refs = mapping(entry["art_colors"], field + ".art_colors")
        colors(refs, set(refs), field + ".art_colors")
    if "action_colors" in entry:
        _validate_action_colors(entry["action_colors"], field + ".action_colors")
    return entry


def identity_guidance(entry, settings):
    """Retain compatible guidance and adapt composition, surfaces and palette notes to effective settings."""
    base = entry["settings"]
    result = {"id": settings["identity-profile"], "name": entry["name"]}

    base_palette_raw = base["palette"]
    base_palette = (
        colors(catalog(base_palette_raw), BRAND, "palette")
        if isinstance(base_palette_raw, str)
        else base_palette_raw
    )
    same_palette = settings.get("palette") == base_palette
    same_direction = settings["art-direction"] == base["art-direction"]

    if same_direction:
        result["roles"] = entry["roles"]
        result["theme_guidance"] = {
            k: v for k, v in entry["theme_guidance"].items()
            if settings["themes"] in ("both", k)
        }
        result["direction"] = entry["direction"]
        if "ui" in entry:
            result["ui"] = dict(entry["ui"])
        if same_palette:
            if "palette_guidance" in entry:
                result["palette_guidance"] = entry["palette_guidance"]
            if "art_colors" in entry:
                result["art_colors"] = entry["art_colors"]
            if "action_colors" in entry:
                result["action_colors"] = {
                    k: v for k, v in entry["action_colors"].items()
                    if settings["themes"] in ("both", k)
                }
        else:
            result["palette_guidance"] = PALETTE_ADAPTED_GUIDANCE

    comp_mode = settings["composition-mode"]
    if comp_mode != "preserve":
        comp_variants = entry.get("composition_modes", {})
        if same_direction and comp_mode in comp_variants:
            result["composition"] = comp_variants[comp_mode]
        elif comp_mode == base["composition-mode"]:
            result["composition"] = entry["composition"]
        else:
            result["composition"] = COMPOSITION_FALLBACKS[comp_mode]

    surf_mode = settings["surface-treatment"]
    if surf_mode != "preserve":
        surf_variants = entry.get("surface_treatments", {})
        if same_direction and surf_mode in surf_variants:
            result["surfaces"] = surf_variants[surf_mode]
        elif surf_mode == base["surface-treatment"]:
            result["surfaces"] = entry["surfaces"]
        else:
            result["surfaces"] = SURFACE_FALLBACKS[surf_mode]

    return result


def resolve_profiles(settings, entry=None):
    """Return only the selected guidance. Keep user preferences separate from effects."""
    selected = {}
    identity = settings.get("identity-profile", "preserve")
    if identity != "preserve":
        selected["identity"] = identity_guidance(entry or identity_entry(identity), settings)
    for kind, selector, option, variants in (
        ("asset", "asset-style", "asset-color-mode", "color_modes"),
        ("motion", "motion-profile", "motion-intensity", "intensities"),
    ):
        name, choice = settings[selector], settings[option]
        if name == choice == "preserve":
            continue
        filename = f"{kind}-profiles.yaml"
        profiles = versioned_catalog(filename, "profiles")
        field = f"{filename}.profiles.{name}"
        profile = dict(mapping(profiles.get(name), field))
        options = mapping(profile.pop(variants, None), f"{field}.{variants}")
        guidance = options.get(choice)
        if not isinstance(guidance, str) or not guidance.strip():
            raise ValueError(f"{field}.{variants}.{choice}: missing guidance")
        selected[kind] = {"id": name, **profile}
        if kind == "motion":
            selected[kind]["effective_intensity"] = None if name == "static" else choice
            selected[kind]["intensity_behavior"] = guidance
        else:
            selected[kind]["color_strategy"] = guidance
    return selected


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


def resolve(invocation, project=None, *, include_sources=False, include_profiles=False):
    saved = {} if project is None else layer(project, project=True)
    given = layer(invocation)
    defaults = {"mode": "audit", "themes": "both", "preserve-layout": True,
                "accent-mode": "preserve", "accent-distribution": "auto",
                **dict.fromkeys(PROFILE_CHOICES, "preserve")}
    # Keep the exact 0.4 output for legacy callers unless they request provenance.
    if include_sources or (set(saved) | set(given)) & (set(ART_CHOICES) | {"identity-profile"}):
        defaults.update(dict.fromkeys(ART_CHOICES, "preserve"))
        defaults["identity-profile"] = "preserve"

    saved_id = saved.get("identity-profile", "preserve")
    identity = given.get("identity-profile", saved_id)
    entry = identity_entry(identity) if identity != "preserve" else None
    profile = layer(entry["settings"]) if entry else {}
    layers = [("default", defaults), ("project", saved)]
    # A stored profile supplies the base for its saved refinements. Switching
    # profiles replaces only the identity dimensions, never operational fields.
    if entry:
        layers.insert(1 if identity == saved_id else 2, (f"profile:{identity}", profile))
    layers.append(("invocation", given))
    result, sources = {}, {}
    for origin, values in layers:
        result.update(values)
        sources.update(dict.fromkeys(values, origin))
    if result["mode"] == "audit" and "scope" not in result:
        result["scope"] = "all"
        sources["scope"] = "default"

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
    if include_sources:
        sources.setdefault("color-overrides", "default")
        bindings = {
            target: {"source": "invocation" if target in given.get("color-overrides", {}) else "project",
                     "binding": spec}
            for target, spec in targets.items()
        }
        if len({binding["source"] for binding in bindings.values()}) > 1:
            sources["color-overrides"] = "mixed"
        result["sources"] = sources
        result["override-sources"] = bindings
        result["replaced-project-fields"] = sorted(
            field for field in saved
            if saved[field] != (targets if field == "color-overrides" else result[field])
        )
    if entry or include_profiles:
        # Validate the active asset and motion catalog references even when
        # callers only need the expanded settings of a complete profile.
        guidance = resolve_profiles(result, entry)
        if include_profiles:
            result["profiles"] = guidance
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("invocation", nargs="?", type=Path, help="YAML request, defaults to stdin")
    parser.add_argument("--project", type=Path, help="optional versioned identity YAML")
    parser.add_argument("--profiles", action="store_true",
                        help="include selected identity, asset and motion guidance")
    parser.add_argument("--sources", action="store_true",
                        help="include explicit defaults, decision origins and retained target bindings")
    args = parser.parse_args()
    try:
        request = load(args.invocation.read_text(encoding="utf-8") if args.invocation else sys.stdin.read())
        saved = load(args.project.read_text(encoding="utf-8")) if args.project else None
        if args.project and saved is None:
            raise ValueError("project: empty configuration")
        settings = resolve(request, saved, include_sources=args.sources, include_profiles=args.profiles)
        print(json.dumps(settings, indent=2, ensure_ascii=False))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
