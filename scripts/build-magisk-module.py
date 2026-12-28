#!/usr/bin/env python3
"""Build a deterministic, flashable Magisk module ZIP for S10 camera fallback."""

from pathlib import Path
import hashlib
import stat
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULE_SRC = REPO_ROOT / "magisk-module"
CAMERA_FEATURE_SRC = REPO_ROOT / "patches" / "resources" / "camera-feature.ultrawide.xml"
BUILD_DIR = REPO_ROOT / "build"
FIXED_ZIP_TIME = (2026, 12, 27, 0, 0, 0)

STATIC_ENTRIES = [
    ("META-INF/com/google/android/update-binary", MODULE_SRC / "META-INF/com/google/android/update-binary", 0o755),
    ("META-INF/com/google/android/updater-script", MODULE_SRC / "META-INF/com/google/android/updater-script", 0o644),
    ("module.prop", MODULE_SRC / "module.prop", 0o644),
    ("customize.sh", MODULE_SRC / "customize.sh", 0o644),
    ("auto_mount", MODULE_SRC / "auto_mount", 0o644),
    ("system/cameradata/camera-feature.xml", CAMERA_FEATURE_SRC, 0o644),
]


def parse_module_prop(path: Path) -> dict[str, str]:
    props: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep:
            props[key.strip()] = value.strip()
    return props


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_module(output_path: Path | None = None) -> Path:
    props = parse_module_prop(MODULE_SRC / "module.prop")
    mod_id = props["id"]
    version = props["version"]
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    out = output_path or (BUILD_DIR / f"{mod_id}-{version}.zip")

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, src_path, mode in STATIC_ENTRIES:
            if not src_path.is_file():
                raise FileNotFoundError(f"Missing required source file: {src_path}")
            info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix
            info.external_attr = ((stat.S_IFREG | mode) & 0xFFFF) << 16
            zf.writestr(info, src_path.read_bytes())

    return out


def write_checksums(zip_path: Path) -> Path:
    entries = [
        ("patches/resources/camera-feature.ultrawide.xml", CAMERA_FEATURE_SRC),
        ("analysis/findings/camera-feature.xml", REPO_ROOT / "analysis/findings/camera-feature.xml"),
        (f"build/{zip_path.name}", zip_path),
    ]
    lines = [f"{sha256_file(path)}  {label}" for label, path in entries if path.is_file()]
    sums_path = BUILD_DIR / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums_path


def main() -> int:
    out_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    zip_path = build_module(out_arg)
    digest = sha256_file(zip_path)
    if out_arg is None:
        sums_path = write_checksums(zip_path)
        print(f"Built: {zip_path} ({zip_path.stat().st_size} bytes)")
        print(f"SHA256: {digest}")
        print(f"Checksums: {sums_path}")
    else:
        print(f"{digest}  {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
