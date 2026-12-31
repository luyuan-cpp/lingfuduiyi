#!/usr/bin/env python3
"""Build < 4 MiB minigame initial boot bundle + config-driven per-theme remote packs.

Key guarantees:
1. Initial boot bundle (`core-boot.zip`) stays strictly <= 4 MiB across all theme/orientation builds.
2. Build-time selection (`config/theme_delivery.json` or CLI `--theme`) chooses which primary theme is
   physically built into the local client package (without bloating the package with all 3 themes).
3. All 3 themes (`dao_q`, `coc_cartoon`, `native`) ALWAYS get standalone landscape & portrait remote
   CDN zip packs generated directly from `./art` so players on ANY single-theme build can switch to
   another theme at runtime by downloading its configured source pack on demand.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART_DIR = ROOT / "art"
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"
STREAMING_DIR = ROOT / "client" / "Assets" / "StreamingAssets"
CDN_DIST_DIR = ROOT / "cdn-dist"
DEFAULT_THEME_CONFIG = ROOT / "config" / "theme_delivery.json"

ALL_THEMES = ("dao_q", "coc_cartoon", "native")
THEME_DISPLAY_NAMES = {
    "dao_q": "道家Q版新春风",
    "coc_cartoon": "欧美卡通奇幻风",
    "native": "青瓷星澜仙侠风",
}
MASTER1TO1_SKIP_NAMES = {"master_approved.png", "master_1920x1080.png", "master_1080x1920.png", "qa_composite.png"}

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


def is_runtime_art_file(p: Path) -> bool:
    if not p.is_file():
        return False
    if p.suffix.lower() not in (".png", ".jpg", ".json"):
        return False
    if p.name in MASTER1TO1_SKIP_NAMES or p.name.endswith(".generation.json"):
        return False
    return True


def collect_theme_source_files(theme_id: str, portrait: bool) -> list[tuple[Path, str]]:
    """Collect runtime files for a standalone downloadable theme pack directly from ./art."""
    entries: list[tuple[Path, str]] = []
    if portrait:
        pdir = ART_DIR / "themes" / theme_id / "ui" / "portrait"
        if pdir.exists():
            for fp in sorted(pdir.rglob("*")):
                if is_runtime_art_file(fp):
                    entries.append((fp, fp.relative_to(ART_DIR).as_posix()))
        return entries

    # Landscape pack: includes UI 1:1 shells/slices/layouts + theme board & hero previews
    if theme_id == "dao_q":
        mroot = ART_DIR / "ui" / "master1to1"
        if mroot.exists():
            for fp in sorted(mroot.rglob("*")):
                if is_runtime_art_file(fp):
                    entries.append((fp, fp.relative_to(ART_DIR).as_posix()))
        for extra in ("boards/board-01/background.png", "characters/hero-01/avatar-512.png"):
            ep = ART_DIR / extra
            if ep.exists():
                entries.append((ep, extra))
        tmanifest = ART_DIR / "themes" / "dao_q" / "theme_manifest.json"
        if tmanifest.exists():
            entries.append((tmanifest, "themes/dao_q/theme_manifest.json"))
    else:
        troot = ART_DIR / "themes" / theme_id
        if troot.exists():
            for fp in sorted(troot.rglob("*")):
                if not is_runtime_art_file(fp):
                    continue
                rel = fp.relative_to(ART_DIR).as_posix()
                if "/ui/portrait/" in rel:
                    continue
                entries.append((fp, rel))
    return entries


def write_zip_bundle(zip_path: Path, files: list[tuple[Path, str]]) -> tuple[int, str]:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fp, arcname in files:
            zf.write(fp, arcname)
    raw = zip_path.read_bytes()
    return len(raw), sha256_bytes(raw)


def load_delivery_config(config_path: Path) -> dict:
    if config_path.exists():
        return json.loads(config_path.read_text(encoding="utf-8"))
    return {
        "schema": "lingfuduiyi.theme-delivery.v1",
        "primary_theme": "dao_q",
        "builtin_themes": list(ALL_THEMES),
        "build_orientation": "both",
        "allow_runtime_download": True,
        "cdn_base_url": "https://cdn.example.com/lingfuduiyi",
        "themes": [],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build < 4 MiB boot bundle + config-driven per-theme remote CDN packs")
    parser.add_argument("--config", type=Path, default=DEFAULT_THEME_CONFIG)
    parser.add_argument("--theme", choices=["", "all", *ALL_THEMES], default="")
    parser.add_argument("--orientation", choices=["", "both", "landscape", "portrait"], default="")
    parser.add_argument("--cdn-base-url", default="")
    args = parser.parse_args()

    if not CLIENT_ART_DIR.exists():
        raise SystemExit("Run tools/sync_art_to_unity.py first.")

    cfg = load_delivery_config(args.config)
    if args.theme == "all":
        primary_theme = cfg.get("primary_theme", "dao_q")
        if primary_theme not in ALL_THEMES:
            primary_theme = "dao_q"
        builtin_themes = list(ALL_THEMES)
        active_theme = "all"
    elif args.theme in ALL_THEMES:
        primary_theme = args.theme
        builtin_themes = [args.theme]
        active_theme = args.theme
    else:
        primary_theme = cfg.get("primary_theme", "dao_q")
        if primary_theme not in ALL_THEMES:
            primary_theme = "dao_q"
        raw_builtins = [t for t in (cfg.get("builtin_themes") or [primary_theme]) if t in ALL_THEMES]
        if primary_theme not in raw_builtins:
            raw_builtins.insert(0, primary_theme)
        builtin_themes = raw_builtins
        active_theme = "all" if len(builtin_themes) == len(ALL_THEMES) else primary_theme

    active_orientation = args.orientation or cfg.get("build_orientation", "both")
    if active_orientation not in ("both", "landscape", "portrait"):
        active_orientation = "both"

    cdn_base_url = (args.cdn_base_url or cfg.get("cdn_base_url") or "https://cdn.example.com/lingfuduiyi").rstrip("/")
    allow_runtime_download = bool(cfg.get("allow_runtime_download", True))

    STREAMING_DIR.mkdir(parents=True, exist_ok=True)
    CDN_DIST_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Pack core-boot and non-theme shared bundles from synced client/Assets/Art
    groups: dict[str, list[tuple[Path, str]]] = {}
    for p in sorted(CLIENT_ART_DIR.rglob("*")):
        if not p.is_file() or p.name == "art_sync_manifest.json" or p.suffix == ".meta":
            continue
        rel = p.relative_to(CLIENT_ART_DIR).as_posix()
        if rel.startswith("themes/"):
            # Theme packs are generated authoritatively from ./art below so all 3 remote packs always exist
            continue
        groups.setdefault(pack_group(rel), []).append((p, rel))

    # 2. Always build standalone remote theme packs (landscape + portrait) for ALL 3 themes directly from ./art
    theme_pack_meta: dict[str, dict] = {}
    for tid in ALL_THEMES:
        l_files = collect_theme_source_files(tid, portrait=False)
        p_files = collect_theme_source_files(tid, portrait=True)
        l_grp = f"remote-theme-{tid}"
        p_grp = f"remote-theme-{tid}-portrait"
        if l_files:
            groups[l_grp] = l_files
        if p_files:
            groups[p_grp] = p_files
        theme_pack_meta[tid] = {"l_grp": l_grp, "p_grp": p_grp}

    bundles = []
    bundle_by_name: dict[str, dict] = {}
    boot_bytes = 0
    for grp, files in sorted(groups.items()):
        zip_name = f"{grp}.zip"
        zip_path = CDN_DIST_DIR / zip_name
        sz, digest = write_zip_bundle(zip_path, files)
        is_boot = grp == "core-boot"
        if is_boot:
            boot_bytes = sz
        rec = {
            "name": grp,
            "zip_file": zip_name,
            "bytes": sz,
            "file_count": len(files),
            "sha256": digest,
            "is_boot_package": is_boot,
        }
        bundles.append(rec)
        bundle_by_name[grp] = rec

    if boot_bytes <= 0 or boot_bytes > MAX_BOOT_PACKAGE_BYTES:
        raise SystemExit(
            f"BOOT PACKAGE VIOLATION: core-boot.zip is {boot_bytes / 1048576:.3f} MiB (limit 4.000 MiB)"
        )

    # 3. Emit config-driven StreamingAssets/theme_delivery.json (ordered by priority, primary_theme first)
    existing_cfg_by_id = {
        t.get("theme_id"): t for t in (cfg.get("themes") or []) if isinstance(t, dict) and t.get("theme_id")
    }
    ordered_ids = [primary_theme] + [t for t in ALL_THEMES if t != primary_theme]
    builtin_set = set(builtin_themes)
    delivery_themes = []
    for idx, tid in enumerate(ordered_ids, start=1):
        prev = existing_cfg_by_id.get(tid, {})
        l_rec = bundle_by_name.get(f"remote-theme-{tid}", {})
        p_rec = bundle_by_name.get(f"remote-theme-{tid}-portrait", {})
        delivery_themes.append({
            "theme_id": tid,
            "display_name": prev.get("display_name") or THEME_DISPLAY_NAMES.get(tid, tid),
            "priority": idx,
            "builtin": tid in builtin_set,
            "source_url": (prev.get("source_url") or "").rstrip("/"),
            "landscape_zip": l_rec.get("zip_file", f"remote-theme-{tid}.zip"),
            "landscape_bytes": int(l_rec.get("bytes", 0)),
            "landscape_sha256": l_rec.get("sha256", ""),
            "portrait_zip": p_rec.get("zip_file", f"remote-theme-{tid}-portrait.zip"),
            "portrait_bytes": int(p_rec.get("bytes", 0)),
            "portrait_sha256": p_rec.get("sha256", ""),
        })

    delivery_out = {
        "schema": "lingfuduiyi.theme-delivery.v1",
        "primary_theme": primary_theme,
        "builtin_themes": builtin_themes,
        "build_orientation": active_orientation,
        "allow_runtime_download": allow_runtime_download,
        "cdn_base_url": cdn_base_url,
        "themes": delivery_themes,
    }
    (STREAMING_DIR / "theme_delivery.json").write_text(
        json.dumps(delivery_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    manifest = {
        "schema": "lingfuduiyi.cdn-manifest.v4",
        "build_theme": active_theme,
        "primary_theme": primary_theme,
        "builtin_themes": builtin_themes,
        "build_orientation": active_orientation,
        "cdn_base_url": cdn_base_url,
        "boot_bytes": boot_bytes,
        "boot_limit_bytes": MAX_BOOT_PACKAGE_BYTES,
        "bundles": bundles,
    }
    (STREAMING_DIR / "cdn_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"CDN_OK theme={active_theme} primary={primary_theme} builtin={','.join(builtin_themes)} "
        f"orientation={active_orientation} boot={boot_bytes / 1048576:.3f}MiB (<4MiB) bundles={len(bundles)}"
    )
    for b in bundles:
        print(f"  - {b['name']:32s} {b['file_count']:4d} files  {b['bytes'] / 1048576:6.2f} MiB")


if __name__ == "__main__":
    main()
