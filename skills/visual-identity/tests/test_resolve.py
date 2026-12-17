"""From the skill directory, run python3 -m unittest discover -s tests -v."""
import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import resolve as resolver

DEFAULTS = {
    "asset-style": "preserve", "asset-color-mode": "preserve",
    "motion-profile": "preserve", "motion-intensity": "preserve",
}


class ResolutionTests(unittest.TestCase):
    def test_legacy_defaults_and_audit(self):
        self.assertEqual(resolver.resolve({}), {
            "mode": "audit", "scope": "all", "themes": "both", "preserve-layout": True,
            "accent-mode": "preserve", "accent-distribution": "auto", "color-overrides": {}, **DEFAULTS,
        })
        result = resolver.resolve({"palette": "petroleum-blue", "mode": "apply"})
        self.assertEqual(result["palette"]["primary"], "#285E70")
        self.assertEqual(result["mode"], "apply")
        self.assertNotIn("scope", result)

    def test_legacy_preset_patch_and_override_precedence(self):
        saved = resolver.load("""
            schema_version: 1
            accent-palette:
              preset: editorial
              colors: {accent-1: {light: "#123456"}}
            color-overrides:
              title: {accent: accent-1, dark: "#abcdef"}
              icon: {accent: accent-2}
        """)
        original = resolver.resolve({}, saved)
        self.assertEqual(original["color-overrides"]["title"],
                         {"light": "#123456", "dark": "#abcdef"})
        request = {"accent-palette": "aurora", "themes": "light",
                   "color-overrides": {"icon": {"accent": "accent-3"}}}
        self.assertEqual(resolver.resolve(request, saved)["color-overrides"], {
            "title": {"light": "#6654A1"}, "icon": {"light": "#41886B"},
        })
        self.assertEqual(resolver.resolve({"color-overrides": {}}, saved)["color-overrides"], {})

    def test_custom_colors_and_preserved_geometry(self):
        request = resolver.load("""
            palette:
              primary: "#152234"
              primary_dark: "#B5C4DE"
              primary_soft: "#A9B4C8"
              primary_deep: "#102136"
            accent-palette:
              colors: {accent-7: {light: "#473b19", dark: "#e5ce89"}}
            color-overrides: {badge: {accent: accent-7, dark: "#FFEEBB"}}
            asset-color-mode: adaptive
            preserve-layout: false
        """)
        result = resolver.resolve(request)
        self.assertEqual(result["palette"], request["palette"])
        self.assertEqual(result["color-overrides"]["badge"], {"light": "#473b19", "dark": "#FFEEBB"})
        self.assertFalse(result["preserve-layout"])
        self.assertEqual(resolver.resolve_profiles(result)["asset"]["id"], "preserve")

    def test_project_choices_can_be_overridden_independently(self):
        saved = {"schema_version": 1, "asset-style": "digital", "asset-color-mode": "hybrid",
                 "motion-profile": "luminous", "motion-intensity": "expressive",
                 "scope": "branding", "themes": "dark", "preserve-layout": False}
        request = {"asset-style": "preserve", "motion-profile": "static",
                   "scope": "auth", "preserve-layout": True}
        result = resolver.resolve(request, saved)
        self.assertEqual(result, {
            "asset-style": "preserve", "asset-color-mode": "hybrid", "motion-profile": "static",
            "motion-intensity": "expressive", "mode": "audit", "scope": "auth", "themes": "dark",
            "preserve-layout": True, "accent-mode": "preserve", "accent-distribution": "auto",
            "color-overrides": {},
        })
        self.assertIsNone(resolver.resolve_profiles(result)["motion"]["effective_intensity"])
        self.assertEqual(resolver.resolve_profiles(resolver.resolve(DEFAULTS, saved)), {})

    def test_scope_and_layout_never_expand(self):
        for scope in ("auth", "frontend", "branding", "all", None):
            for mode in ("audit", "preview", "apply"):
                with self.subTest(scope=scope, mode=mode):
                    request = {"asset-style": "realistic", "motion-profile": "cinematic", "mode": mode}
                    if scope:
                        request["scope"] = scope
                    result = resolver.resolve(request)
                    self.assertEqual(result.get("scope"), scope or ("all" if mode == "audit" else None))
                    self.assertIs(result["preserve-layout"], True)
                    self.assertEqual(result["mode"], mode)

    def test_reject_invalid_options_in_either_layer(self):
        for field in DEFAULTS:
            for bad in ("unknown", None, 1, False, ["preserve"], {"preset": "natural"}):
                with self.subTest(field=field, invalid=bad):
                    with self.assertRaisesRegex(ValueError, field):
                        resolver.resolve({field: bad})
                    with self.assertRaisesRegex(ValueError, field):
                        resolver.resolve(DEFAULTS, {"schema_version": 1, field: bad})

    def test_reject_conflicts_and_bad_yaml(self):
        for request, field in [
            ({"motion-profile": "static", "motion-intensity": "fast"}, "motion-intensity"),
            ({"asset-mode": "natural"}, "asset-mode"),
            ({"palette": "aurora"}, "unknown preset"),
            ({"accent-palette": {"colors": {"accent-1": {"light": "#000000"}}}}, "accent-1"),
            ({"color-overrides": {"hero": {"accent": "accent-9"}}}, "hero.accent"),
            ({"preserve-layout": "true"}, "preserve-layout"),
        ]:
            with self.subTest(request=request), self.assertRaisesRegex(ValueError, field):
                resolver.resolve(request)
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            resolver.load("asset-style: digital\nasset-style: minimalist")
        for saved in ({"schema_version": True}, {"schema_version": 2}, {"schema_version": 1, "mode": "apply"}):
            with self.assertRaisesRegex(ValueError, "project"):
                resolver.resolve({}, saved)

    def test_idempotent_resolution_preserves_inputs(self):
        request = {"mode": "preview", "asset-style": "illustrative", "motion-profile": "natural",
                   "accent-palette": "aurora", "accent-distribution": "categorical",
                   "color-overrides": {"hero": {"accent": "accent-3"}}}
        saved = {"schema_version": 1, "asset-color-mode": "hybrid", "motion-intensity": "subtle",
                 "palette": "petroleum-blue", "themes": "dark"}
        before = deepcopy((request, saved))
        first = resolver.resolve(request, saved)
        snapshot = deepcopy(first)
        guidance = resolver.resolve_profiles(first)
        second = resolver.resolve(request, saved)
        self.assertEqual(first, snapshot)
        self.assertEqual(first, second)
        self.assertEqual(guidance, resolver.resolve_profiles(second))
        self.assertEqual((request, saved), before)

    def test_read_only_cli(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / "identity.yaml"
            source = "schema_version: 1\nasset-style: sculptural\nscope: frontend\naccent-distribution: section\n"
            project.write_text(source, encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts/resolve.py"), "--project", str(project), "--profiles"]
            result = subprocess.run(command, input="mode: preview", cwd=tmp, text=True,
                                    check=True, capture_output=True)
            data = json.loads(result.stdout)
            self.assertEqual(data["accent-distribution"], "section")
            self.assertEqual(data["profiles"]["asset"]["id"], "sculptural")
            self.assertNotIn("motion", data["profiles"])
            invalid = subprocess.run(command, input="motion-profile: unknown", cwd=tmp,
                                     capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("motion-profile", invalid.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [project])
            self.assertEqual(project.read_text(encoding="utf-8"), source)


class DistributionTests(unittest.TestCase):
    def test_legacy_request_and_saved_settings_default_to_auto(self):
        saved = {"schema_version": 1, "scope": "frontend", "accent-palette": "editorial",
                 "color-overrides": {"guide": {"accent": "accent-2"}}}
        request = {"mode": "apply", "accent-mode": "expressive", "motion-profile": "cinematic",
                   "motion-intensity": "expressive", "asset-style": "realistic", "asset-color-mode": "hybrid"}
        result = resolver.resolve(request, saved)
        self.assertEqual(result["accent-distribution"], "auto")
        self.assertEqual(result, resolver.resolve({**request, "accent-distribution": "auto"}, saved))
        self.assertEqual(result["color-overrides"]["guide"], {"light": "#70568E", "dark": "#B5A0D6"})

    def test_explicit_distribution_replaces_project_preference_only(self):
        saved = {"schema_version": 1, "accent-distribution": "section", "themes": "dark",
                 "scope": "auth", "preserve-layout": True, "accent-mode": "subtle"}
        baseline = resolver.resolve({"mode": "preview"}, saved)
        self.assertEqual(baseline["accent-distribution"], "section")
        for choice in ("auto", "section", "categorical"):
            request = {"mode": "preview", "accent-distribution": choice}
            self.assertEqual(resolver.resolve(request, saved), {**baseline, "accent-distribution": choice})
            self.assertNotIn("scope", resolver.resolve(request))

    def test_reject_invalid_distribution_even_if_shadowed(self):
        for bad in ("preserve", "category", "AUTO", "", None, True, 3, [], {}):
            with self.subTest(value=bad):
                with self.assertRaisesRegex(ValueError, "accent-distribution"):
                    resolver.resolve({"accent-distribution": bad})
                with self.assertRaisesRegex(ValueError, "accent-distribution"):
                    resolver.resolve({"accent-distribution": "auto"},
                                     {"schema_version": 1, "accent-distribution": bad})

    def test_distribution_never_creates_assignments_or_changes_mode(self):
        for mode in ("preserve", "monochrome", "subtle", "expressive"):
            for choice in ("auto", "section", "categorical"):
                with self.subTest(mode=mode, distribution=choice):
                    request = {"accent-mode": mode, "accent-distribution": choice,
                               "accent-palette": "editorial", "themes": "dark", "scope": "frontend"}
                    result = resolver.resolve(request)
                    self.assertEqual(result["accent-mode"], mode)
                    self.assertEqual(result["color-overrides"], {})
                    self.assertEqual(resolver.resolve_profiles(result), {})
                    request["color-overrides"] = {"topic": {"accent": "accent-2", "dark": "#ABCDEF"}}
                    self.assertEqual(resolver.resolve(request),
                                     {**result, "color-overrides": {"topic": {"dark": "#ABCDEF"}}})

    def test_palette_switch_keeps_target_ids_or_reports_missing_slot(self):
        saved = {"schema_version": 1, "accent-distribution": "categorical", "accent-palette": "editorial",
                 "color-overrides": {"topic": {"accent": "accent-3"}}}
        result = resolver.resolve({"accent-palette": "aurora"}, saved)
        self.assertEqual(result["color-overrides"], {"topic": {"light": "#41886B", "dark": "#85D3AF"}})
        custom = {"colors": {"accent-1": {"light": "#556677", "dark": "#AABBCC"}}}
        with self.assertRaisesRegex(ValueError, "topic.accent: unknown reference 'accent-3'"):
            resolver.resolve({"accent-palette": custom}, saved)
        self.assertEqual(resolver.resolve({"color-overrides": {}}, saved)["color-overrides"], {})


class ProfileTests(unittest.TestCase):
    def test_style_and_motion_are_independent_and_can_share_an_id(self):
        artwork = {"asset-style": "luminous", "asset-color-mode": "natural"}
        playback = {"motion-profile": "luminous", "motion-intensity": "subtle"}
        combined = resolver.resolve_profiles(resolver.resolve({**artwork, **playback}))
        art = resolver.resolve_profiles(resolver.resolve(artwork))
        motion = resolver.resolve_profiles(resolver.resolve(playback))
        self.assertEqual(set(art), {"asset"})
        self.assertEqual(set(motion), {"motion"})
        self.assertEqual(combined, {**art, **motion})

    def test_load_only_active_catalogs(self):
        with patch.object(resolver, "versioned_catalog", wraps=resolver.versioned_catalog) as read:
            colors = resolver.resolve({"palette": "petroleum-blue", "accent-palette": "aurora",
                                       "accent-distribution": "categorical"})
            self.assertEqual(resolver.resolve_profiles(colors), {})
            read.assert_called_once_with("accent-palettes.yaml", "palettes")
            read.reset_mock()
            resolver.resolve_profiles(resolver.resolve({"motion-intensity": "moderate"}))
            read.assert_called_once_with("motion-profiles.yaml", "profiles")
            read.reset_mock()
            resolver.resolve_profiles(resolver.resolve({"asset-style": "minimalist"}))
            read.assert_called_once_with("asset-profiles.yaml", "profiles")

    def test_all_graphic_and_motion_combinations(self):
        shared = {"name", "description", "characteristics", "accessibility", "performance"}
        for kind, selector, option, variants, extra in (
            ("asset", "asset-style", "asset-color-mode", "color_modes", {"detail", "constraints", "sizes"}),
            ("motion", "motion-profile", "motion-intensity", "intensities", {"strategies"}),
        ):
            catalog = resolver.versioned_catalog(f"{kind}-profiles.yaml", "profiles")
            self.assertEqual(set(catalog), resolver.PROFILE_CHOICES[selector])
            for name, entry in catalog.items():
                for field in shared | extra:
                    self.assertTrue(entry[field].strip())
                self.assertEqual(set(entry[variants]), resolver.PROFILE_CHOICES[option])
                for choice, guidance in entry[variants].items():
                    with self.subTest(profile=name, choice=choice):
                        self.assertTrue(guidance.strip())
                        settings = resolver.resolve({selector: name, option: choice})
                        selected = resolver.resolve_profiles(settings)
                        if name == choice == "preserve":
                            self.assertEqual(selected, {})
                            continue
                        self.assertEqual(set(selected), {kind})
                        profile = selected[kind]
                        self.assertEqual(profile["id"], name)
                        self.assertNotIn(variants, profile)
                        if kind == "asset":
                            self.assertEqual(profile["color_strategy"], guidance)
                        else:
                            self.assertEqual(profile["intensity_behavior"], guidance)
                            self.assertEqual(profile["effective_intensity"], None if name == "static" else choice)

    def test_invalid_catalog_fails_only_when_selected(self):
        with TemporaryDirectory() as tmp, patch.object(resolver, "ASSETS", Path(tmp)):
            path = Path(tmp) / "motion-profiles.yaml"
            settings = resolver.resolve({"motion-profile": "natural"})
            for source, issue in (("schema_version: 2", "schema_version"),
                                  ("schema_version: 1\nprofiles: {}", "natural"),
                                  ("schema_version: 1\nprofiles: {natural: {intensities: {}}}", "preserve")):
                path.write_text(source, encoding="utf-8")
                self.assertEqual(resolver.resolve_profiles(resolver.resolve({})), {})
                with self.assertRaisesRegex(ValueError, issue):
                    resolver.resolve_profiles(settings)


class IdentityTests(unittest.TestCase):
    def test_legacy_output_and_explicit_preserve(self):
        request = {"palette": "petroleum-blue", "accent-palette": "editorial",
                   "mode": "preview", "scope": "all"}
        legacy = resolver.resolve(request)
        defaults = dict.fromkeys(("identity-profile", "art-direction", "composition-mode",
                                  "surface-treatment"), "preserve")
        self.assertTrue(defaults.keys().isdisjoint(legacy))
        self.assertEqual(resolver.resolve({**request, "identity-profile": "preserve"}),
                         {**legacy, **defaults})
        traced = resolver.resolve(request, include_sources=True)
        for key in defaults:
            self.assertEqual(traced[key], "preserve")
            self.assertEqual(traced["sources"][key], "default")

    def test_four_complete_profiles(self):
        glow = {"primary": "#6654A1", "primary_dark": "#B5A6F0",
                "primary_soft": "#EBE5F5", "primary_deep": "#30283F"}
        cases = {
            "editorial-elegance": ("petroleum-blue", "editorial", "expressive", "categorical",
                                   "realistic", "hybrid", "cinematic", "moderate", "editorial", "atmospheric"),
            "transformation-glow": (glow, "aurora", "expressive", "categorical",
                                    "luminous", "hybrid", "luminous", "expressive", "luminous", "atmospheric"),
            "botanical-realism": ("forest-green", "botanical", "subtle", "categorical",
                                  "realistic", "hybrid", "natural", "subtle", "botanical", "atmospheric"),
            "minimal-realism": ("forest-green", "earth", "subtle", "section",
                                "realistic", "natural", "natural", "subtle", "minimal", "neutral"),
        }
        fields = ("palette", "accent-palette", "accent-mode", "accent-distribution", "asset-style",
                  "asset-color-mode", "motion-profile", "motion-intensity", "art-direction", "surface-treatment")
        self.assertEqual(set(resolver.versioned_catalog("identity-profiles.yaml", "profiles")), set(cases))
        for name, values in cases.items():
            with self.subTest(profile=name):
                expected = resolver.resolve({**dict(zip(fields, values)), "composition-mode": "enhanced"})
                actual = resolver.resolve({"identity-profile": name}, include_profiles=True)
                guidance = actual.pop("profiles")
                self.assertEqual(actual, {**expected, "identity-profile": name})
                self.assertEqual(guidance["asset"]["id"], actual["asset-style"])
                self.assertEqual(guidance["motion"]["id"], actual["motion-profile"])
                self.assertEqual(set(guidance["identity"]["theme_guidance"]), {"light", "dark"})
                self.assertTrue(guidance["identity"]["roles"])
                if name == "transformation-glow":
                    refs = set(guidance["identity"]["art_colors"].values())
                    self.assertEqual(refs, {"#15C7B7", "#3A7CFF", "#9B5CFF", "#F3B29D", "#0D0E12"})
                    self.assertTrue(refs.isdisjoint(actual["palette"].values()))

    def test_new_profile_and_explicit_overrides_with_provenance(self):
        saved = {"schema_version": 1, "identity-profile": "minimal-realism",
                 "scope": "auth", "themes": "dark", "preserve-layout": False,
                 "palette": "olive-green", "motion-intensity": "subtle",
                 "color-overrides": {"topic": {"accent": "accent-2"}, "leaf": {"accent": "accent-1"}}}
        request = {"identity-profile": "editorial-elegance", "accent-palette": "vibrant",
                   "motion-profile": "luminous", "motion-intensity": "expressive", "mode": "preview",
                   "composition-mode": "immersive", "color-overrides": {"leaf": {"accent": "accent-4"}}}
        before = deepcopy((request, saved))
        result = resolver.resolve(request, saved, include_sources=True, include_profiles=True)
        self.assertEqual(result, resolver.resolve(request, saved, include_sources=True, include_profiles=True))
        self.assertEqual(before, (request, saved))
        self.assertEqual(result["palette"]["primary"], "#285E70")
        self.assertEqual(result["sources"]["palette"], "profile:editorial-elegance")
        self.assertEqual(result["sources"]["scope"], "project")
        self.assertEqual(result["sources"]["accent-palette"], "invocation")
        self.assertEqual(result["sources"]["color-overrides"], "mixed")
        self.assertEqual(result["override-sources"]["topic"]["source"], "project")
        self.assertEqual(result["override-sources"]["leaf"]["source"], "invocation")
        self.assertIn("palette", result["replaced-project-fields"])
        self.assertEqual(result["color-overrides"], {"topic": {"dark": "#BE9CFF"}, "leaf": {"dark": "#FFAC75"}})
        self.assertEqual(result["profiles"]["motion"]["id"], "luminous")
        self.assertEqual(result["profiles"]["motion"]["effective_intensity"], "expressive")
        base_comp = resolver.identity_entry("editorial-elegance")["composition"]
        self.assertIn("composition", result["profiles"]["identity"])
        self.assertNotEqual(result["profiles"]["identity"]["composition"], base_comp)
        self.assertEqual(set(result["profiles"]["identity"]["theme_guidance"]), {"dark"})

    def test_same_profile_keeps_saved_refinements_and_preserve_bypasses_expansion(self):
        saved = {"schema_version": 1, "identity-profile": "botanical-realism",
                 "surface-treatment": "tinted", "motion-profile": "static"}
        base_surfaces = resolver.identity_entry("botanical-realism")["surfaces"]
        for request in ({}, {"identity-profile": "botanical-realism"}):
            result = resolver.resolve(request, saved, include_profiles=True)
            self.assertEqual(result["surface-treatment"], "tinted")
            self.assertIn("surfaces", result["profiles"]["identity"])
            self.assertNotEqual(result["profiles"]["identity"]["surfaces"], base_surfaces)
            self.assertIsNone(result["profiles"]["motion"]["effective_intensity"])
            self.assertEqual(result["palette"]["primary"], "#35634E")
        bypass = resolver.resolve({"identity-profile": "preserve"}, saved)
        self.assertNotIn("palette", bypass)
        self.assertEqual(bypass["surface-treatment"], "tinted")
        self.assertEqual(bypass["motion-profile"], "static")
        self.assertEqual(bypass["art-direction"], "preserve")

    def test_independent_controls_and_guidance(self):
        for field, choices in resolver.ART_CHOICES.items():
            for value in choices:
                with self.subTest(field=field, value=value):
                    result = resolver.resolve({field: value}, include_profiles=True)
                    self.assertEqual(result[field], value)
                    self.assertEqual(result["profiles"], {})
                    self.assertNotIn("palette", result)
                    self.assertTrue(result["preserve-layout"])
        result = resolver.resolve({"identity-profile": "transformation-glow", "art-direction": "minimal",
                                   "motion-profile": "static", "surface-treatment": "neutral"},
                                  include_profiles=True)
        self.assertEqual(set(result["profiles"]["identity"]), {"name", "id", "composition", "surfaces"})
        self.assertNotEqual(result["profiles"]["identity"]["surfaces"],
                            resolver.identity_entry("transformation-glow")["surfaces"])
        self.assertIsNone(result["profiles"]["motion"]["effective_intensity"])

    def test_operational_fields_never_come_from_identity(self):
        for name in resolver.IDENTITIES:
            with self.subTest(profile=name):
                req = {"identity-profile": name, "mode": "apply"}
                self.assertNotIn("scope", resolver.resolve(req))
                project = {"schema_version": 1, "scope": "branding", "themes": "light",
                           "preserve-layout": False}
                result = resolver.resolve(req, project)
                for key in ("scope", "themes", "preserve-layout"):
                    self.assertEqual(result[key], project[key])
                self.assertEqual(result["mode"], "apply")
                saved = resolver.resolve({}, {**project, "identity-profile": name})
                self.assertEqual(saved["mode"], "audit")

    def test_persisted_bindings_rebind_or_fail(self):
        saved = {"schema_version": 1, "accent-palette": "editorial",
                 "color-overrides": {"item": {"accent": "accent-5", "dark": "#AABBCC"}}}
        request = {"identity-profile": "transformation-glow"}
        self.assertEqual(resolver.resolve(request, saved)["color-overrides"],
                         {"item": {"light": "#546CC1", "dark": "#AABBCC"}})
        request["accent-palette"] = {"colors": {"accent-1": {"light": "#123456", "dark": "#ABCDEF"}}}
        with self.assertRaisesRegex(ValueError, "item.accent: unknown reference 'accent-5'"):
            resolver.resolve(request, saved)
        self.assertEqual(resolver.resolve({**request, "color-overrides": {}}, saved)["color-overrides"], {})

    def test_reject_invalid_fields_and_values_in_both_layers(self):
        for field in ("identity-profile", "art-direction", "composition-mode", "surface-treatment"):
            for bad in (None, [], {}, 1, False, "unknown"):
                with self.subTest(field=field, value=bad):
                    with self.assertRaisesRegex(ValueError, field):
                        resolver.resolve({field: bad})
                    with self.assertRaisesRegex(ValueError, field):
                        resolver.resolve({field: "preserve"}, {"schema_version": 1, field: bad})
        for field in ("validate-articulation", "profiles", "sources"):
            with self.assertRaisesRegex(ValueError, field):
                resolver.resolve({field: False})

    def test_selective_catalog_loading(self):
        with patch.object(resolver, "versioned_catalog", wraps=resolver.versioned_catalog) as read:
            resolver.resolve({"identity-profile": "preserve", "palette": "forest-green"},
                             include_sources=True, include_profiles=True)
            read.assert_not_called()
            resolver.resolve({"identity-profile": "minimal-realism", "motion-profile": "preserve",
                              "motion-intensity": "preserve"}, include_profiles=True)
            self.assertEqual([call.args[0] for call in read.call_args_list],
                             ["identity-profiles.yaml", "accent-palettes.yaml", "asset-profiles.yaml"])

    def test_reject_malformed_catalog_and_operational_injection(self):
        name = "transformation-glow"
        entry = resolver.identity_entry(name)
        with TemporaryDirectory() as tmp, patch.object(resolver, "ASSETS", Path(tmp)):
            path = Path(tmp) / "identity-profiles.yaml"
            path.write_text("schema_version: true\nprofiles: {}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "schema_version"):
                resolver.resolve({"identity-profile": name})
            bad_entries = [
                ({**entry, "theme_guidance": {"light": "only"}}, "theme_guidance"),
                ({**entry, "art_colors": {"red": "#FFF"}}, "art_colors.red"),
                ({**entry, "settings": {}}, "missing settings"),
                ({**entry, "settings": {**entry["settings"], "palette": {"primary": "#000000"}}}, "palette"),
            ]
            for key in ("mode", "scope", "themes", "preserve-layout", "identity-profile", "color-overrides"):
                bad_entries.append(({**entry, "settings": {**entry["settings"], key: "invalid"}}, key))
            for invalid, issue in bad_entries:
                with self.subTest(issue=issue):
                    data = {"schema_version": 1, "profiles": {name: invalid}}
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, issue):
                        resolver.resolve({"identity-profile": name})

    def test_reject_missing_catalog_references(self):
        original = resolver.versioned_catalog
        for filename, reference in (("accent-palettes.yaml", "editorial"),
                                    ("asset-profiles.yaml", "realistic"),
                                    ("motion-profiles.yaml", "cinematic")):
            def missing(path, section):
                return {} if path == filename else original(path, section)
            with self.subTest(catalog=filename), patch.object(resolver, "versioned_catalog", side_effect=missing):
                with self.assertRaisesRegex(ValueError, reference):
                    resolver.resolve({"identity-profile": "editorial-elegance"})

    def test_cli_expansion_is_read_only(self):
        with TemporaryDirectory() as tmp:
            request = Path(tmp) / "request.yaml"
            content = "identity-profile: transformation-glow\nmode: preview\nscope: all\n"
            request.write_text(content, encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts/resolve.py"), str(request), "--profiles", "--sources"]
            result = subprocess.run(command, cwd=tmp, text=True, capture_output=True, check=True)
            data = json.loads(result.stdout)
            self.assertEqual(data["profiles"]["identity"]["id"], "transformation-glow")
            self.assertEqual(data["sources"]["scope"], "invocation")
            self.assertEqual(list(Path(tmp).iterdir()), [request])
            self.assertEqual(request.read_text(encoding="utf-8"), content)

    def test_v07_ui_guidance_action_colors_and_effective_overrides(self):
        # 1. All four profiles expose complete UI guidance; transformation-glow exposes theme-scoped action_colors
        # separate from art_colors and brand palette.
        for name in resolver.IDENTITIES:
            with self.subTest(profile=name):
                res = resolver.resolve({"identity-profile": name, "scope": "all", "mode": "preview"},
                                       include_profiles=True)
                ident = res["profiles"]["identity"]
                self.assertEqual(set(ident["ui"]), resolver.UI_FIELDS)
                self.assertTrue(all(v.strip() for v in ident["ui"].values()))
                self.assertTrue(ident["palette_guidance"].strip())
                if name == "transformation-glow":
                    self.assertEqual(set(ident["action_colors"]), {"light", "dark"})
                    self.assertEqual(ident["action_colors"]["dark"]["fill"], "#F3B29D")
                    self.assertEqual(ident["action_colors"]["dark"]["text"], "#0D0E12")
                    self.assertNotIn("#F3B29D", res["palette"].values())
                    # Single-theme request filters action_colors cleanly
                    dark_only = resolver.resolve(
                        {"identity-profile": name, "themes": "dark", "scope": "all", "mode": "preview"},
                        include_profiles=True,
                    )
                    self.assertEqual(set(dark_only["profiles"]["identity"]["action_colors"]), {"dark"})

        # 2. Replacing enhanced with immersive returns distinct immersive guidance; preserve omits composition/surfaces.
        base_ed = resolver.resolve({"identity-profile": "editorial-elegance"}, include_profiles=True)
        imm_ed = resolver.resolve(
            {"identity-profile": "editorial-elegance", "composition-mode": "immersive"},
            include_profiles=True,
        )
        self.assertNotEqual(
            imm_ed["profiles"]["identity"]["composition"],
            base_ed["profiles"]["identity"]["composition"],
        )
        pres_ed = resolver.resolve(
            {"identity-profile": "editorial-elegance", "composition-mode": "preserve",
             "surface-treatment": "preserve"},
            include_profiles=True,
        )
        self.assertNotIn("composition", pres_ed["profiles"]["identity"])
        self.assertNotIn("surfaces", pres_ed["profiles"]["identity"])

        # 3. Overriding editorial-elegance palette to forest-green must NOT instruct petroleum blue!
        forest_ed = resolver.resolve(
            {"identity-profile": "editorial-elegance", "palette": "forest-green", "scope": "all", "mode": "preview"},
            include_profiles=True,
        )
        serialized = json.dumps(forest_ed["profiles"]["identity"], ensure_ascii=False).lower()
        self.assertNotIn("petróleo", serialized)
        self.assertNotIn("petroleo", serialized)
        self.assertEqual(forest_ed["palette"]["primary"], "#35634E")

        # 4. Overriding transformation-glow palette omits default peach action_colors and art_colors.
        forest_glow = resolver.resolve(
            {"identity-profile": "transformation-glow", "palette": "forest-green", "scope": "all", "mode": "preview"},
            include_profiles=True,
        )
        self.assertNotIn("action_colors", forest_glow["profiles"]["identity"])
        self.assertNotIn("art_colors", forest_glow["profiles"]["identity"])

        # 5. Color-only call preserves legacy output and keeps accent-mode: preserve intact.
        color_only = resolver.resolve(
            {"palette": "petroleum-blue", "accent-palette": "editorial", "scope": "all", "mode": "preview"}
        )
        self.assertEqual(color_only["accent-mode"], "preserve")
        self.assertNotIn("identity-profile", color_only)
        self.assertEqual(resolver.resolve_profiles(color_only), {})
