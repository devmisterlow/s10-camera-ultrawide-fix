#!/usr/bin/env python3
"""Offline verification tests for the camera_ultrawide_fix Magisk module."""

import hashlib
import importlib.util
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
ORIG_XML = REPO_ROOT / "analysis" / "findings" / "camera-feature.xml"
PATCHED_XML = REPO_ROOT / "patches" / "resources" / "camera-feature.ultrawide.xml"
MODULE_DIR = REPO_ROOT / "magisk-module"
BUILDER_PATH = REPO_ROOT / "scripts" / "build-magisk-module.py"
WORKAROUND_SH = REPO_ROOT / "scripts" / "ultrawide-workaround.sh"

EXPECTED_ORIG_SHA = "cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129"
EXPECTED_PATCHED_SHA = "875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b"

EXPECTED_VALUE_CHANGES = {
    "SUPPORT_BACK_DUAL_PORTRAIT": "false",
    "SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT": "false",
    "SUPPORT_SEAMLESS_ZOOM": "false",
    "BACK_NORMAL_CAMERA_ID": "50",
    "BACK_WIDE_CAMERA_ID": "-1",
    "BACK_TELE_CAMERA_ID": "-1",
    "SUPPORT_BACK_WIDE_PRO": "false",
    "SUPPORT_HYPER_LAPSE_SUPER_STEADY": "false",
    "BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_3840X2160_60FPS": "false",
    "BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_1920X1080_60FPS": "false",
    "BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_3840X1644_60FPS": "false",
    "BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_1920X824_60FPS": "false",
}

CAMCORDER_ATTR_OVERRIDES = {
    "super-vdis": "false",
    "seamless-zoom-support": "false",
    "hdr10": "false",
}


def load_builder():
    spec = importlib.util.spec_from_file_location("build_magisk_module", BUILDER_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_local_tags(path: Path) -> dict[str, dict[str, str]]:
    root = ET.parse(path).getroot()
    return {elem.attrib["name"]: dict(elem.attrib) for elem in root.findall("local")}


class TestCameraFeatureConfig(unittest.TestCase):
    def test_xml_hashes_match_verified_artifacts(self):
        self.assertEqual(sha256_bytes(ORIG_XML.read_bytes()), EXPECTED_ORIG_SHA)
        self.assertEqual(sha256_bytes(PATCHED_XML.read_bytes()), EXPECTED_PATCHED_SHA)

    def test_only_expected_minimal_flags_and_camcorder_attrs_changed(self):
        orig = parse_local_tags(ORIG_XML)
        patched = parse_local_tags(PATCHED_XML)
        self.assertEqual(set(patched.keys()) - set(orig.keys()), {"BACK_NORMAL_CAMERA_ID"})
        self.assertEqual(set(orig.keys()) - set(patched.keys()), set())

        changed_value_tags = {}
        for name, pattrs in patched.items():
            oattrs = orig.get(name)
            if oattrs == pattrs:
                continue
            if oattrs is None:
                changed_value_tags[name] = pattrs.get("value")
                continue
            if oattrs.get("value") != pattrs.get("value"):
                changed_value_tags[name] = pattrs.get("value")
            for k in set(oattrs.keys()) | set(pattrs.keys()):
                if k == "value":
                    continue
                if oattrs.get(k) != pattrs.get(k):
                    self.assertTrue(name.startswith("BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_"), name)
                    self.assertIn(k, CAMCORDER_ATTR_OVERRIDES, f"Unexpected attr diff {name}.{k}")
                    self.assertEqual(pattrs.get(k), CAMCORDER_ATTR_OVERRIDES[k], f"{name}.{k}")

        self.assertEqual(changed_value_tags, EXPECTED_VALUE_CHANGES)

    def test_zoom_lens_adapter_crash_regression_guard(self):
        patched = parse_local_tags(PATCHED_XML)
        normal_id = patched["BACK_NORMAL_CAMERA_ID"]["value"]
        wide_id = patched["BACK_WIDE_CAMERA_ID"]["value"]
        tele_id = patched["BACK_TELE_CAMERA_ID"]["value"]
        self.assertEqual(normal_id, "50")
        self.assertNotEqual(normal_id, wide_id, "Duplicate normal/wide ID triggers ZoomLensListAdapter Range crash")
        self.assertEqual(wide_id, "-1")
        self.assertEqual(tele_id, "-1")
        self.assertEqual(patched["SUPPORT_SEAMLESS_ZOOM"]["value"], "false")

    def test_rear_camcorder_60fps_and_unsupported_video_features_disabled(self):
        patched = parse_local_tags(PATCHED_XML)
        self.assertEqual(patched["SUPPORT_HYPER_LAPSE_SUPER_STEADY"]["value"], "false")
        for name, attrs in patched.items():
            if not name.startswith("BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_"):
                continue
            if name.endswith("_60FPS"):
                self.assertEqual(attrs.get("value"), "false", f"{name} crashes S5K3P9 with VIDIOC_S_FMT EINVAL")
            for attr in ("super-vdis", "seamless-zoom-support", "hdr10"):
                if attr in attrs:
                    self.assertEqual(attrs[attr], "false", f"{name}.{attr} must be false for ID 50")


class TestMagiskModuleMetadataAndScripts(unittest.TestCase):
    def test_module_prop_required_fields(self):
        builder = load_builder()
        props = builder.parse_module_prop(MODULE_DIR / "module.prop")
        for key in ("id", "name", "version", "versionCode", "author", "description"):
            self.assertIn(key, props)
            self.assertTrue(props[key], f"{key} must be non-empty")
        self.assertEqual(props["id"], "camera_ultrawide_fix")
        self.assertEqual(props["version"], "v1.1.0")
        self.assertEqual(props["versionCode"], "110")

    def test_customize_sh_pins_hashes_and_sanitizes_60fps_prefs(self):
        text = (MODULE_DIR / "customize.sh").read_text(encoding="utf-8")
        self.assertIn(EXPECTED_ORIG_SHA, text)
        self.assertIn(EXPECTED_PATCHED_SHA, text)
        self.assertIn("46c0ae64ef15855d88132fc136adc6f212512bd7ae05534e74f0e4f1da6b0312", text)
        for code in ("83", "42", "122", "125"):
            self.assertIn(code, text)

    def test_shell_scripts_syntax_valid(self):
        for path in (
            MODULE_DIR / "META-INF/com/google/android/update-binary",
            MODULE_DIR / "customize.sh",
        ):
            res = subprocess.run(["sh", "-n", str(path)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"sh -n failed for {path}: {res.stderr}")
        res = subprocess.run(["bash", "-n", str(WORKAROUND_SH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"bash -n failed for {WORKAROUND_SH}: {res.stderr}")


class TestMagiskModuleZipBuild(unittest.TestCase):
    def test_build_is_deterministic_valid_and_has_expected_modes(self):
        builder = load_builder()
        with tempfile.TemporaryDirectory() as tmp:
            z1 = builder.build_module(Path(tmp) / "m1.zip")
            z2 = builder.build_module(Path(tmp) / "m2.zip")
            self.assertEqual(z1.read_bytes(), z2.read_bytes(), "ZIP build must be byte-for-byte deterministic")

            with zipfile.ZipFile(z1, "r") as zf:
                self.assertIsNone(zf.testzip())
                expected_names = {
                    "META-INF/com/google/android/update-binary",
                    "META-INF/com/google/android/updater-script",
                    "module.prop",
                    "customize.sh",
                    "auto_mount",
                    "system/cameradata/camera-feature.xml",
                }
                self.assertEqual(set(zf.namelist()), expected_names)
                self.assertEqual(zf.read("META-INF/com/google/android/updater-script"), b"#MAGISK\n")
                self.assertEqual(
                    sha256_bytes(zf.read("system/cameradata/camera-feature.xml")),
                    EXPECTED_PATCHED_SHA,
                )

                ub_mode = stat.S_IMODE(zf.getinfo("META-INF/com/google/android/update-binary").external_attr >> 16)
                xml_mode = stat.S_IMODE(zf.getinfo("system/cameradata/camera-feature.xml").external_attr >> 16)
                prop_mode = stat.S_IMODE(zf.getinfo("module.prop").external_attr >> 16)
                self.assertEqual(ub_mode, 0o755)
                self.assertEqual(xml_mode, 0o644)
                self.assertEqual(prop_mode, 0o644)


if __name__ == "__main__":
    unittest.main()
