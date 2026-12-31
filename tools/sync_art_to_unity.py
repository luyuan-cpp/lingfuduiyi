#!/usr/bin/env python3
"""Curated lossless art sync from ./art submodule into ./client/Assets/Art.

Strictly repository-relative paths so any cloned machine reproduces the exact Unity
art tree without duplicating Git LFS binaries inside the client repo.
Also emits flat JsonUtility-compatible Assets/Art/ui/controls/nine_slice_borders.json
from art/ui/controls/manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART_DIR = ROOT / "art"
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"
STREAMING_DIR = ROOT / "client" / "Assets" / "StreamingAssets"
DEFAULT_THEME_CONFIG = ROOT / "config" / "theme_delivery.json"

ALL_THEMES = ("dao_q", "coc_cartoon", "native")

SYNC_SUBDIRS = [
    "ui/controls",
    "ui/master1to1",
    "ui/icons",
    "ui/rank",
    "ui/empty",
    "branding",
    "boards",
    "scenes",
    "packs",
    "cards/art",
    "cards/components",
    "cards/atlases",
    "characters",
    "fx",
    "animations",
    "audio",
    "themes",
]

# Skip QA/master source bloat inside ui/master1to1 (keep only runtime shell_empty.png, slices/*.png, layout*.json)
MASTER1TO1_SKIP_NAMES = {"master_approved.png", "master_1920x1080.png", "master_1080x1920.png", "qa_composite.png"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_if_changed(src: Path, dst: Path) -> tuple[bool, int]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    sz = src.stat().st_size
    if dst.exists() and dst.stat().st_size == sz and sha256_file(src) == sha256_file(dst):
        return False, sz
    shutil.copy2(src, dst)
    return True, sz


def emit_nine_slice_borders(expected_rels: set[str]) -> int:
    src_manifest = ART_DIR / "ui" / "controls" / "manifest.json"
    borders = []
    seen = set()
    if src_manifest.exists():
        data = json.loads(src_manifest.read_text(encoding="utf-8"))
        for ctrl in data.get("controls", []):
            for v in ctrl.get("variants", []):
                if not v.get("nineSlice"):
                    continue
                bp = v.get("borderLBRTPixels") or []
                if len(bp) != 4:
                    continue
                fname = Path(v["file"]).name
                if f"ui/controls/{fname}" not in expected_rels or fname in seen:
                    continue
                seen.add(fname)
                borders.append({
                    "file": fname,
                    "l": float(bp[0]),
                    "b": float(bp[1]),
                    "r": float(bp[2]),
                    "t": float(bp[3]),
                })
    # Also include 9-slice borders from Xuanming 1:1 master layout.json slices
    master_root = ART_DIR / "ui" / "master1to1"
    if master_root.exists():
        for lp in sorted(master_root.glob("*/layout.json")):
            ldata = json.loads(lp.read_text(encoding="utf-8"))
            sid = ldata.get("screenId", lp.parent.name)
            for sl in ldata.get("slices", []):
                sb = sl.get("sliceBorder") or []
                if len(sb) == 4 and any(v > 0 for v in sb):
                    rel_check = f"ui/master1to1/{sid}/slices/{Path(sl['file']).name}"
                    key = f"master1to1/{sid}/slices/{Path(sl['file']).name}"
                    if rel_check not in expected_rels or key in seen:
                        continue
                    seen.add(key)
                    borders.append({
                        "file": key,
                        "l": float(sb[0]),
                        "b": float(sb[1]),
                        "r": float(sb[2]),
                        "t": float(sb[3]),
                    })
    # Also include 9-slice borders from synced multi-theme landscape & portrait 1:1 layout.json slices
    themes_root = ART_DIR / "themes"
    if themes_root.exists():
        theme_layouts = list(themes_root.glob("*/ui/*/layout.json")) + list(themes_root.glob("*/ui/*/*/layout.json"))
        for lp in sorted(theme_layouts):
            ldata = json.loads(lp.read_text(encoding="utf-8"))
            rel_dir = lp.parent.relative_to(ART_DIR).as_posix()
            for sl in ldata.get("slices", []):
                sb = sl.get("sliceBorder") or []
                if len(sb) == 4 and any(v > 0 for v in sb):
                    key = f"{rel_dir}/slices/{Path(sl['file']).name}"
                    if key not in expected_rels or key in seen:
                        continue
                    seen.add(key)
                    borders.append({
                        "file": key,
                        "l": float(sb[0]),
                        "b": float(sb[1]),
                        "r": float(sb[2]),
                        "t": float(sb[3]),
                    })
    out_path = CLIENT_ART_DIR / "ui" / "controls" / "nine_slice_borders.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"borders": borders}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(borders)


def load_delivery_config(config_path: Path) -> dict:
    if config_path.exists():
        return json.loads(config_path.read_text(encoding="utf-8"))
    return {
        "primary_theme": "dao_q",
        "builtin_themes": list(ALL_THEMES),
        "build_orientation": "both",
        "allow_runtime_download": True,
        "cdn_base_url": "https://cdn.example.com/lingfuduiyi",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync art submodule into client/Assets/Art with config-driven -GameTheme & -Orientation physical pruning")
    parser.add_argument("--config", type=Path, default=DEFAULT_THEME_CONFIG, help="Path to theme_delivery.json")
    parser.add_argument("--theme", choices=["", "all", *ALL_THEMES], default="", help="Override primary/builtin theme (empty reads config/theme_delivery.json)")
    parser.add_argument("--orientation", choices=["", "both", "landscape", "portrait"], default="", help="Override UI orientation (empty reads config/theme_delivery.json)")
    args = parser.parse_args()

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

    if not ART_DIR.exists():
        raise SystemExit(f"Missing art submodule: {ART_DIR}")
    CLIENT_ART_DIR.mkdir(parents=True, exist_ok=True)
    STREAMING_DIR.mkdir(parents=True, exist_ok=True)

    synced = []
    copied = 0
    removed = 0
    total_bytes = 0
    expected_rels: set[str] = {"ui/controls/nine_slice_borders.json", "art_sync_manifest.json"}
    builtin_set = set(builtin_themes)

    for sub in SYNC_SUBDIRS:
        sdir = ART_DIR / sub
        if not sdir.exists():
            continue
        for p in sorted(sdir.rglob("*")):
            if not p.is_file():
                continue
            if p.suffix.lower() not in (".png", ".jpg", ".json", ".wav"):
                continue
            if sub in ("ui/master1to1", "themes") and (p.name in MASTER1TO1_SKIP_NAMES or p.name.endswith(".generation.json")):
                continue
            rel = p.relative_to(ART_DIR).as_posix()
            if sub == "themes":
                parts = rel.split("/")
                if len(parts) >= 2 and parts[1] not in builtin_set:
                    continue
                if active_orientation == "landscape" and "/ui/portrait/" in rel:
                    continue
                if active_orientation == "portrait" and "/ui/" in rel and "/ui/portrait/" not in rel:
                    continue
            expected_rels.add(rel)
            changed, sz = copy_if_changed(p, CLIENT_ART_DIR / rel)
            if changed:
                copied += 1
            total_bytes += sz
            synced.append({"path": rel, "bytes": sz, "sha256": sha256_file(CLIENT_ART_DIR / rel)})

    # Remove stale synced files & pruned theme directories (clean bottom-up pass including orphan dir .meta)
    for sub in SYNC_SUBDIRS:
        dst_sub = CLIENT_ART_DIR / sub
        if not dst_sub.exists():
            continue
        for p in sorted(dst_sub.rglob("*"), reverse=True):
            if p.is_file() and p.suffix != ".meta":
                rel = p.relative_to(CLIENT_ART_DIR).as_posix()
                if rel not in expected_rels:
                    p.unlink()
                    removed += 1
                    fmeta = p.with_name(p.name + ".meta")
                    if fmeta.exists():
                        fmeta.unlink()
        for _ in range(6):
            cleaned_any = False
            for p in sorted(dst_sub.rglob("*"), reverse=True):
                if p.is_file() and p.suffix == ".meta":
                    target = p.with_suffix("")
                    if not target.exists():
                        p.unlink()
                        cleaned_any = True
                elif p.is_dir() and not any(p.iterdir()):
                    p.rmdir()
                    dmeta = p.with_name(p.name + ".meta")
                    if dmeta.exists():
                        dmeta.unlink()
                    cleaned_any = True
            if not cleaned_any:
                break

    ns_count = emit_nine_slice_borders(expected_rels)
    manifest = {
        "schema": "lingfuduiyi.unity-art-sync.v3",
        "build_theme": active_theme,
        "build_orientation": active_orientation,
        "total_files": len(synced),
        "copied_files": copied,
        "removed_stale_files": removed,
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / 1048576, 2),
        "nine_slice_borders_count": ns_count,
        "files": synced,
    }
    (CLIENT_ART_DIR / "art_sync_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (STREAMING_DIR / "build_theme.json").write_text(
        json.dumps(
            {
                "build_theme": active_theme,
                "primary_theme": primary_theme,
                "builtin_themes": builtin_themes,
                "build_orientation": active_orientation,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"SYNC_OK theme={active_theme} primary={primary_theme} builtin={','.join(builtin_themes)} orientation={active_orientation} files={len(synced)} copied={copied} removed={removed} size={manifest['total_mib']}MiB nine_slice={ns_count}")


if __name__ == "__main__":
    main()
