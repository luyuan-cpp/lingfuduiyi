#!/usr/bin/env python3
"""Build < 4 MiB minigame initial boot bundle + remote CDN bundle manifest.

Guarantees WeChat / Douyin / Kuaishou / QQ / Bilibili / Alipay / Poki / YouTube Playables
first-package compliance while streaming full 6 boards, 121 card illustrations, and 30 FX
atlases on demand from CDN / Addressables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"
STREAMING_DIR = ROOT / "client" / "Assets" / "StreamingAssets"
CDN_DIST_DIR = ROOT / "cdn-dist"

MAX_BOOT_PACKAGE_BYTES = 4 * 1024 * 1024  # 4 MiB minigame hard cap

# Minimal initial boot assets: core 9-slice Spring UI controls + compact logo + starter hero/boss avatars
BOOT_ALLOW_PATHS = {
    "ui/controls/nine_slice_borders.json",
    "ui/controls/panel_main.png",
    "ui/controls/panel_modal.png",
    "ui/controls/panel_tooltip.png",
    "ui/controls/title_plaque.png",
    "ui/controls/button_primary--normal.png",
    "ui/controls/button_primary--pressed.png",
    "ui/controls/button_primary--disabled.png",
    "ui/controls/button_primary--selected.png",
    "ui/controls/button_secondary--normal.png",
    "ui/controls/button_secondary--pressed.png",
    "ui/controls/button_secondary--disabled.png",
    "ui/controls/button_danger--normal.png",
    "ui/controls/button_danger--pressed.png",
    "ui/controls/tab_horizontal--normal.png",
    "ui/controls/tab_horizontal--selected.png",
    "ui/controls/input_field--normal.png",
    "ui/controls/list_row--normal.png",
    "branding/logo-compact.png",
    "characters/hero-01/avatar-128.png",
    "characters/hero-01/power.png",
    "characters/hero-02/avatar-128.png",
    "characters/hero-02/power.png",
    "characters/hero-03/avatar-128.png",
    "characters/hero-03/power.png",
    "characters/enemy-01/avatar-128.png",
    "cards/components/common-01.png",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pack_group(rel: str) -> str:
    if rel in BOOT_ALLOW_PATHS:
        return "core-boot"
    if rel.startswith("themes/"):
        parts = rel.split("/", 4)
        tname = parts[1] if len(parts) >= 2 else "extra"
        if "/ui/portrait/" in rel:
            return f"remote-theme-{tname}-portrait"
        return f"remote-theme-{tname}"
    if rel.startswith("ui/master1to1/"):
        return "remote-ui-master1to1"
    if rel.startswith(("boards/", "scenes/")):
        return "remote-boards-scenes"
    if rel.startswith("cards/"):
        return "remote-cards-art"
    if rel.startswith("animations/"):
        ent = rel.split("/", 2)[1]
        if ent.startswith(("hero-", "enemy-")):
            return "remote-characters-fx"
        if ent.startswith("collectible-f01-"):
            return "remote-anim-minions-f01"
        if ent.startswith("collectible-f02-"):
            return "remote-anim-minions-f02"
        if ent.startswith("collectible-f03-"):
            return "remote-anim-minions-f03"
        if ent.startswith("collectible-"):
            return "remote-anim-minions-neutral"
        return "remote-anim-tokens-classic"
    if rel.startswith(("characters/", "fx/")):
        return "remote-characters-fx"
    if rel.startswith("audio/"):
        return "remote-audio-pack"
    return "remote-ui-extended"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build < 4 MiB minigame boot bundle + per-theme/orientation CDN manifest")
    parser.add_argument("--theme", choices=["all", "dao_q", "coc_cartoon", "native"], default="all")
    parser.add_argument("--orientation", choices=["both", "landscape", "portrait"], default="both")
    args = parser.parse_args()

    if not CLIENT_ART_DIR.exists():
        raise SystemExit("Run tools/sync_art_to_unity.py first.")

    STREAMING_DIR.mkdir(parents=True, exist_ok=True)
    CDN_DIST_DIR.mkdir(parents=True, exist_ok=True)

    groups: dict[str, list[Path]] = {}
    for p in sorted(CLIENT_ART_DIR.rglob("*")):
        if not p.is_file() or p.name == "art_sync_manifest.json" or p.suffix == ".meta":
            continue
        rel = p.relative_to(CLIENT_ART_DIR).as_posix()
        if rel.startswith("themes/"):
            parts = rel.split("/", 2)
            if args.theme != "all" and len(parts) >= 2 and parts[1] != args.theme:
                continue
            if args.orientation == "landscape" and "/ui/portrait/" in rel:
                continue
            if args.orientation == "portrait" and "/ui/" in rel and "/ui/portrait/" not in rel:
                continue
        groups.setdefault(pack_group(rel), []).append(p)

    # Remove stale theme zips not included in the active build
    active_zips = {f"{grp}.zip" for grp in groups}
    for old_zip in CDN_DIST_DIR.glob("remote-theme-*.zip"):
        if old_zip.name not in active_zips:
            old_zip.unlink()

    bundles = []
    boot_bytes = 0
    for grp, files in sorted(groups.items()):
        zip_name = f"{grp}.zip"
        zip_path = CDN_DIST_DIR / zip_name
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for fp in files:
                zf.write(fp, fp.relative_to(CLIENT_ART_DIR).as_posix())
        raw = zip_path.read_bytes()
        sz = len(raw)
        is_boot = grp == "core-boot"
        if is_boot:
            boot_bytes = sz
        bundles.append({
            "name": grp,
            "zip_file": zip_name,
            "bytes": sz,
            "file_count": len(files),
            "sha256": sha256_bytes(raw),
            "is_boot_package": is_boot,
        })

    if boot_bytes <= 0 or boot_bytes > MAX_BOOT_PACKAGE_BYTES:
        raise SystemExit(
            f"BOOT PACKAGE VIOLATION: core-boot.zip is {boot_bytes / 1048576:.3f} MiB (limit 4.000 MiB)"
        )

    manifest = {
        "schema": "lingfuduiyi.cdn-manifest.v3",
        "build_theme": args.theme,
        "build_orientation": args.orientation,
        "boot_bytes": boot_bytes,
        "boot_limit_bytes": MAX_BOOT_PACKAGE_BYTES,
        "bundles": bundles,
    }
    (STREAMING_DIR / "cdn_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"CDN_OK theme={args.theme} orientation={args.orientation} boot={boot_bytes / 1048576:.3f}MiB (<4MiB) bundles={len(bundles)}")
    for b in bundles:
        print(f"  - {b['name']:24s} {b['file_count']:4d} files  {b['bytes'] / 1048576:6.2f} MiB")


if __name__ == "__main__":
    main()
