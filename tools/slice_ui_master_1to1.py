#!/usr/bin/env python3
"""Xuanming 1:1 Same-Source UI Slicing & True-Font QA Composite Pipeline for 《灵符对弈》.

Implements all 5 Xuanming anti-pitfall algorithms from docs/UI_COMMERCIAL_1TO1_PIPELINE.md:
  1. Strict Flood-Fill + 2px Interior Erosion text clearing on jade/vermilion plaques (zero border bleed).
  2. Border Flood-Fill + solid_inset core protection for light ivory controls cut from parchment.
  3. Alpha Dust Purge (alpha <= 3 -> (0,0,0,0)) & Solidify (alpha >= 248 -> 255).
  4. Offline Lanczos3 pre-downscaling for small icons.
  5. Offline True-Font QA Composite using bundled LXGWWenKaiLite-Medium.ttf + static mask max_diff == 0 check.

All paths are strictly repository-relative.
"""

from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MASTER_ROOT = ROOT / "art" / "ui" / "master1to1"
DEFAULT_FONT = ROOT / "client" / "Assets" / "Resources" / "Fonts" / "LXGWWenKaiLite-Medium.ttf"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def color_dist_sq(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    dr = a[0] - b[0]
    dg = a[1] - b[1]
    db = a[2] - b[2]
    return dr * dr + dg * dg + db * db


def clean_alpha_inplace(im: Image.Image) -> Image.Image:
    """Algorithm 3: Alpha Dust Purge (<=3 -> 0) & Solidify (>=248 -> 255)."""
    rgba = im.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a <= 3:
                px[x, y] = (0, 0, 0, 0)
            elif a >= 248:
                px[x, y] = (r, g, b, 255)
    return rgba


def sample_border_bg_rgb(im: Image.Image) -> tuple[int, int, int]:
    """Median RGB along the 1px outer border of an opaque crop (for paper cutout)."""
    rgba = im.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    rs, gs, bs = [], [], []
    for x in range(w):
        for y in (0, h - 1):
            r, g, b, a = px[x, y]
            if a > 200:
                rs.append(r); gs.append(g); bs.append(b)
    for y in range(1, h - 1):
        for x in (0, w - 1):
            r, g, b, a = px[x, y]
            if a > 200:
                rs.append(r); gs.append(g); bs.append(b)
    if not rs:
        return (245, 236, 215)
    rs.sort(); gs.sort(); bs.sort()
    m = len(rs) // 2
    return (rs[m], gs[m], bs[m])


def cutout_from_paper_border_flood(
    crop: Image.Image,
    solid_inset: tuple[int, int] = (14, 10),
    low_thresh: float = 20.0,
    high_thresh: float = 44.0,
    bg_rgb: tuple[int, int, int] | None = None,
) -> Image.Image:
    """Algorithm 2: Border Flood-Fill + solid_inset core protection (prevents hollowing ivory controls)."""
    rgba = crop.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    if bg_rgb is None:
        bg_rgb = sample_border_bg_rgb(rgba)

    ix, iy = solid_inset
    hi_sq = high_thresh * high_thresh
    visited = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    def in_solid(x: int, y: int) -> bool:
        return ix <= x < w - ix and iy <= y < h - iy

    def try_push(x: int, y: int) -> None:
        if 0 <= x < w and 0 <= y < h and not visited[y][x] and not in_solid(x, y):
            r, g, b, a = px[x, y]
            if a <= 3 or color_dist_sq((r, g, b), bg_rgb) <= hi_sq:
                visited[y][x] = True
                q.append((x, y))

    for x in range(w):
        try_push(x, 0)
        try_push(x, h - 1)
    for y in range(h):
        try_push(0, y)
        try_push(w - 1, y)

    while q:
        cx, cy = q.popleft()
        try_push(cx + 1, cy)
        try_push(cx - 1, cy)
        try_push(cx, cy + 1)
        try_push(cx, cy - 1)

    for y in range(h):
        for x in range(w):
            if not visited[y][x]:
                continue
            r, g, b, a = px[x, y]
            if a <= 3:
                px[x, y] = (0, 0, 0, 0)
                continue
            dist = color_dist_sq((r, g, b), bg_rgb) ** 0.5
            if dist <= low_thresh:
                px[x, y] = (0, 0, 0, 0)
            else:
                t = (dist - low_thresh) / max(1e-6, (high_thresh - low_thresh))
                na = int(round(a * max(0.0, min(1.0, t))))
                px[x, y] = (r, g, b, na)

    return clean_alpha_inplace(rgba)


def erode_mask(mask: list[list[bool]], radius: int = 2) -> list[list[bool]]:
    h = len(mask)
    w = len(mask[0]) if h else 0
    cur = mask
    for _ in range(radius):
        nxt = [[False] * w for _ in range(h)]
        for y in range(1, h - 1):
            row_prev = cur[y - 1]
            row_cur = cur[y]
            row_next = cur[y + 1]
            for x in range(1, w - 1):
                if (
                    row_cur[x]
                    and row_cur[x - 1]
                    and row_cur[x + 1]
                    and row_prev[x]
                    and row_next[x]
                    and row_prev[x - 1]
                    and row_prev[x + 1]
                    and row_next[x - 1]
                    and row_next[x + 1]
                ):
                    nxt[y][x] = True
        cur = nxt
    return cur


def clear_text_interior_eroded(
    crop: Image.Image,
    fill_kind: str = "jade",
    safe_margin: tuple[int, int, int, int] = (24, 12, 24, 12),
    erode_px: int = 2,
) -> Image.Image:
    """Algorithm 1: Strict Flood-Fill + 2px Interior Erosion text removal on plaques/buttons.

    Computes background mask from safe interior rows, BFS-floods non-background from ROI borders to
    obtain strict exterior, inverts and erodes by `erode_px` -> `interior_safe`, then infills only
    inside `interior_safe` using row-wise background median gradient (zero border bleed).
    """
    rgba = crop.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    ml, mt, mr, mb = safe_margin

    def is_bg_pixel(r: int, g: int, b: int, a: int) -> bool:
        if a < 180:
            return False
        if fill_kind == "jade":
            # Deep celadon-jade / emerald plaque background: green dominates red
            return g >= r + 14 and g >= b - 10 and 24 <= g <= 165 and r <= 95
        if fill_kind == "vermilion":
            return r >= g + 35 and r >= b + 35 and 95 <= r <= 230
        if fill_kind == "amber":
            # Warm sunlit golden-oak / amber cartoon button background (distinct from dark brown ink text r < 95)
            return r >= 165 and g >= 95 and b <= 115 and r > g + 20 and g > b + 30
        if fill_kind == "indigo":
            # Deep starlight-indigo or bright cobalt-blue plaque background (distinct from pale silver-white/gold text)
            return b >= r + 16 and 45 <= b <= 255 and r <= 125 and g <= 195
        # Ivory/parchment/celadon-porcelain button background: light pastel, distinct from dark ink text (r < 95)
        return r >= 145 and g >= 155 and b >= 115 and max(r, g, b) - min(r, g, b) <= 95

    bg_mask = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if is_bg_pixel(r, g, b, a):
                bg_mask[y][x] = True

    # BFS from outer borders across non-bg pixels -> strict exterior
    exterior = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    def push_ext(x: int, y: int) -> None:
        if 0 <= x < w and 0 <= y < h and not exterior[y][x] and not bg_mask[y][x]:
            exterior[y][x] = True
            q.append((x, y))

    for x in range(w):
        push_ext(x, 0)
        push_ext(x, h - 1)
    for y in range(h):
        push_ext(0, y)
        push_ext(w - 1, y)
    while q:
        cx, cy = q.popleft()
        push_ext(cx + 1, cy)
        push_ext(cx - 1, cy)
        push_ext(cx, cy + 1)
        push_ext(cx, cy - 1)

    interior = [[not exterior[y][x] for x in range(w)] for y in range(h)]
    interior_safe = erode_mask(interior, radius=erode_px)

    # Also clamp to explicit safe_margin rectangle so corner ornaments stay 100% untouched
    for y in range(h):
        for x in range(w):
            in_safe_rect = (ml <= x < w - mr and mt <= y < h - mb)
            if not in_safe_rect:
                interior_safe[y][x] = False
            elif fill_kind == "ivory":
                # Xuanming safe-rect fallback: interior inside safe_margin of ivory pills has zero gold border
                interior_safe[y][x] = True

    # Compute row-wise median background color across pure bg pixels inside interior_safe
    row_medians: list[tuple[int, int, int] | None] = [None] * h
    global_rs, global_gs, global_bs = [], [], []
    for y in range(mt, max(mt, h - mb)):
        rs, gs, bs = [], [], []
        for x in range(ml, max(ml, w - mr)):
            if interior_safe[y][x] and bg_mask[y][x]:
                r, g, b, _ = px[x, y]
                rs.append(r); gs.append(g); bs.append(b)
                global_rs.append(r); global_gs.append(g); global_bs.append(b)
        if len(rs) >= 8:
            rs.sort(); gs.sort(); bs.sort()
            m = len(rs) // 2
            row_medians[y] = (rs[m], gs[m], bs[m])

    if global_rs:
        global_rs.sort(); global_gs.sort(); global_bs.sort()
        gm = len(global_rs) // 2
        fallback_rgb = (global_rs[gm], global_gs[gm], global_bs[gm])
    else:
        fallback_rgb = (35, 92, 74) if fill_kind == "jade" else (244, 234, 212)

    # Fill missing row medians from nearest valid row
    for y in range(h):
        if row_medians[y] is None:
            for d in range(1, h):
                if y - d >= 0 and row_medians[y - d] is not None:
                    row_medians[y] = row_medians[y - d]
                    break
                if y + d < h and row_medians[y + d] is not None:
                    row_medians[y] = row_medians[y + d]
                    break
            if row_medians[y] is None:
                row_medians[y] = fallback_rgb

    # Dilate text mask by 3px inside interior_safe so pale glow halos around strokes are cleanly erased
    text_dilated = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if interior_safe[y][x] and not bg_mask[y][x]:
                for dy in range(-3, 4):
                    ny = y + dy
                    if 0 <= ny < h:
                        for dx in range(-3, 4):
                            nx = x + dx
                            if 0 <= nx < w and interior_safe[ny][nx]:
                                text_dilated[ny][nx] = True

    # Replace ALL non-bg text pixels and their 3px glow halos strictly inside interior_safe
    for y in range(h):
        mr_, mg_, mb_ = row_medians[y] or fallback_rgb
        for x in range(w):
            if not interior_safe[y][x]:
                continue
            r, g, b, a = px[x, y]
            # Deterministic subtle paper/jade grain (+/- 1) to avoid banding
            grain = ((x * 37 + y * 17) % 3) - 1
            tr = max(0, min(255, mr_ + grain))
            tg = max(0, min(255, mg_ + grain))
            tb = max(0, min(255, mb_ + grain))
            if not bg_mask[y][x] or text_dilated[y][x]:
                px[x, y] = (tr, tg, tb, 255)
            elif color_dist_sq((r, g, b), (mr_, mg_, mb_)) > 22 * 22:
                px[x, y] = (tr, tg, tb, 255)

    return clean_alpha_inplace(rgba)


def infill_shell_rect_parchment(
    shell: Image.Image,
    rect: tuple[int, int, int, int],
    sample_band: int = 8,
    feather: int = 4,
    fill_rgb: tuple[int, int, int] | None = None,
) -> None:
    """Infill a dynamic content region on shell_empty.png seamlessly from surrounding pixels or fill_rgb."""
    x0, y0, rw, rh = rect
    w, h = shell.size
    x1 = min(w, x0 + rw)
    y1 = min(h, y0 + rh)
    x0 = max(0, x0)
    y0 = max(0, y0)
    px = shell.load()

    if fill_rgb is not None:
        fr0, fg0, fb0 = fill_rgb
        for y in range(y0, y1):
            dy_edge = min(y - y0, y1 - 1 - y)
            for x in range(x0, x1):
                grain = ((x * 29 + y * 13) % 3) - 1
                fr = max(0, min(255, fr0 + grain))
                fg = max(0, min(255, fg0 + grain))
                fb = max(0, min(255, fb0 + grain))
                dx_edge = min(x - x0, x1 - 1 - x)
                de = min(dx_edge, dy_edge)
                if feather > 0 and de < feather:
                    ab = (de + 1) / (feather + 1)
                    or_, og_, ob_, oa_ = px[x, y]
                    px[x, y] = (
                        int(round(or_ * (1 - ab) + fr * ab)),
                        int(round(og_ * (1 - ab) + fg * ab)),
                        int(round(ob_ * (1 - ab) + fb * ab)),
                        oa_,
                    )
                else:
                    px[x, y] = (fr, fg, fb, 255)
        return

    # Sample top & bottom horizontal strips just outside rect for smooth vertical parchment gradient
    def sample_strip(sx0: int, sy0: int, sx1: int, sy1: int) -> list[tuple[int, int, int]]:
        cols: list[tuple[int, int, int]] = []
        for x in range(sx0, sx1):
            rs, gs, bs = [], [], []
            for y in range(max(0, sy0), min(h, sy1)):
                r, g, b, a = px[x, y]
                if a > 220 and r >= 180 and g >= 165 and b >= 125:
                    rs.append(r); gs.append(g); bs.append(b)
            if rs:
                rs.sort(); gs.sort(); bs.sort()
                m = len(rs) // 2
                cols.append((rs[m], gs[m], bs[m]))
            else:
                cols.append((244, 235, 214))
        return cols

    top_cols = sample_strip(x0, y0 - sample_band, x1, y0)
    bot_cols = sample_strip(x0, y1, x1, y1 + sample_band)

    # Smooth column arrays horizontally with 9px moving average to eliminate border artifact streaks
    def smooth_cols(arr: list[tuple[int, int, int]], rad: int = 6) -> list[tuple[int, int, int]]:
        n = len(arr)
        out = []
        for i in range(n):
            lo = max(0, i - rad)
            hi = min(n, i + rad + 1)
            cnt = hi - lo
            sr = sum(arr[j][0] for j in range(lo, hi)) // cnt
            sg = sum(arr[j][1] for j in range(lo, hi)) // cnt
            sb = sum(arr[j][2] for j in range(lo, hi)) // cnt
            out.append((sr, sg, sb))
        return out

    top_cols = smooth_cols(top_cols)
    bot_cols = smooth_cols(bot_cols)
    denom = max(1, (y1 - y0 - 1))

    for y in range(y0, y1):
        ty = (y - y0) / denom
        dy_edge = min(y - y0, y1 - 1 - y)
        for x in range(x0, x1):
            idx = x - x0
            tr, tg, tb = top_cols[idx]
            br, bg, bb = bot_cols[idx]
            grain = ((x * 29 + y * 13) % 3) - 1
            fr = max(0, min(255, int(round(tr * (1 - ty) + br * ty)) + grain))
            fg = max(0, min(255, int(round(tg * (1 - ty) + bg * ty)) + grain))
            fb = max(0, min(255, int(round(tb * (1 - ty) + bb * ty)) + grain))
            dx_edge = min(x - x0, x1 - 1 - x)
            de = min(dx_edge, dy_edge)
            if feather > 0 and de < feather:
                alpha_blend = (de + 1) / (feather + 1)
                or_, og_, ob_, oa_ = px[x, y]
                nr = int(round(or_ * (1 - alpha_blend) + fr * alpha_blend))
                ng = int(round(og_ * (1 - alpha_blend) + fg * alpha_blend))
                nb = int(round(ob_ * (1 - alpha_blend) + fb * alpha_blend))
                px[x, y] = (nr, ng, nb, oa_)
            else:
                px[x, y] = (fr, fg, fb, 255)


def infill_jade_tray(shell: Image.Image, rect: tuple[int, int, int, int], feather: int = 6, base_rgb: tuple[int, int, int] = (36, 108, 84)) -> None:
    """Fill a recessed card tray with soft inner bevel shadow & silk grain (no flat box)."""
    x0, y0, rw, rh = rect
    w, h = shell.size
    x1 = min(w, x0 + rw)
    y1 = min(h, y0 + rh)
    x0 = max(0, x0)
    y0 = max(0, y0)
    px = shell.load()
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    rx = max(1.0, (x1 - x0) * 0.5)
    ry = max(1.0, (y1 - y0) * 0.5)
    br0, bg0, bb0 = base_rgb
    for y in range(y0, y1):
        ny = (y - cy) / ry
        dy_edge = min(y - y0, y1 - 1 - y)
        # Subtle top inner recessed shadow
        top_shadow = max(0.0, 1.0 - (y - y0) / 18.0) * 0.22
        for x in range(x0, x1):
            nx = (x - cx) / rx
            dx_edge = min(x - x0, x1 - 1 - x)
            vig = min(1.0, (nx * nx * 0.45 + ny * ny * 0.55))
            shade = 1.0 - 0.26 * vig - top_shadow
            grain = (((x * 31 + y * 19) % 5) - 2)
            fr = max(0, min(255, int(round(br0 * shade)) + grain))
            fg = max(0, min(255, int(round(bg0 * shade)) + grain))
            fb = max(0, min(255, int(round(bb0 * shade)) + grain))
            de = min(dx_edge, dy_edge)
            if feather > 0 and de < feather:
                ab = (de + 1) / (feather + 1)
                or_, og_, ob_, oa_ = px[x, y]
                px[x, y] = (
                    int(round(or_ * (1 - ab) + fr * ab)),
                    int(round(og_ * (1 - ab) + fg * ab)),
                    int(round(ob_ * (1 - ab) + fb * ab)),
                    oa_,
                )
            else:
                px[x, y] = (fr, fg, fb, 255)


def infill_shell_rect_bilinear(
    shell: Image.Image,
    rect: tuple[int, int, int, int],
    sample_band: int = 10,
    feather: int = 12,
) -> None:
    """4-edge smooth parchment interpolation with zero vertical/horizontal streak smears."""
    x0, y0, rw, rh = rect
    w, h = shell.size
    x1 = min(w, x0 + rw)
    y1 = min(h, y0 + rh)
    x0 = max(0, x0)
    y0 = max(0, y0)
    px = shell.load()

    def median_rgb(sx0: int, sy0: int, sx1: int, sy1: int) -> tuple[int, int, int]:
        rs, gs, bs = [], [], []
        for yy in range(max(0, sy0), min(h, sy1)):
            for xx in range(max(0, sx0), min(w, sx1)):
                r, g, b, a = px[xx, yy]
                if a > 220 and r >= 205 and g >= 190 and b >= 155 and abs(r - g) <= 28:
                    rs.append(r); gs.append(g); bs.append(b)
        if not rs:
            return (245, 235, 215)
        rs.sort(); gs.sort(); bs.sort()
        m = len(rs) // 2
        return (rs[m], gs[m], bs[m])

    # Sample 4 clean edge medians & 4 corner medians (completely immune to small ornament streaks)
    c_top = median_rgb(x0, y0 - sample_band, x1, y0)
    c_bot = median_rgb(x0, y1, x1, y1 + sample_band)
    c_left = median_rgb(x0 - sample_band, y0, x0, y1)
    c_right = median_rgb(x1, y0, x1 + sample_band, y1)
    denom_x = max(1, x1 - x0 - 1)
    denom_y = max(1, y1 - y0 - 1)

    for y in range(y0, y1):
        ty = (y - y0) / denom_y
        dy_edge = min(y - y0, y1 - 1 - y)
        vr = c_top[0] * (1 - ty) + c_bot[0] * ty
        vg = c_top[1] * (1 - ty) + c_bot[1] * ty
        vb = c_top[2] * (1 - ty) + c_bot[2] * ty
        for x in range(x0, x1):
            tx = (x - x0) / denom_x
            hr = c_left[0] * (1 - tx) + c_right[0] * tx
            hg = c_left[1] * (1 - tx) + c_right[1] * tx
            hb = c_left[2] * (1 - tx) + c_right[2] * tx
            grain = ((x * 29 + y * 13) % 3) - 1
            fr = max(0, min(255, int(round((vr + hr) * 0.5)) + grain))
            fg = max(0, min(255, int(round((vg + hg) * 0.5)) + grain))
            fb = max(0, min(255, int(round((vb + hb) * 0.5)) + grain))
            dx_edge = min(x - x0, x1 - 1 - x)
            de = min(dx_edge, dy_edge)
            if feather > 0 and de < feather:
                ab = (de + 1) / (feather + 1)
                or_, og_, ob_, oa_ = px[x, y]
                px[x, y] = (
                    int(round(or_ * (1 - ab) + fr * ab)),
                    int(round(og_ * (1 - ab) + fg * ab)),
                    int(round(ob_ * (1 - ab) + fb * ab)),
                    oa_,
                )
            else:
                px[x, y] = (fr, fg, fb, 255)


def infer_node_anchor(nd: dict[str, Any], mw: int, mh: int, is_fullscreen: bool) -> dict[str, Any]:
    """Derive explicit per-UI anchor contract (anchorPreset, anchorMin, anchorMax, pivot, safeAreaBound)."""
    preset_map = {
        "TopLeft": ([0.0, 1.0], [0.0, 1.0], [0.0, 1.0]),
        "TopCenter": ([0.5, 1.0], [0.5, 1.0], [0.5, 1.0]),
        "TopRight": ([1.0, 1.0], [1.0, 1.0], [1.0, 1.0]),
        "MiddleLeft": ([0.0, 0.5], [0.0, 0.5], [0.0, 0.5]),
        "MiddleCenter": ([0.5, 0.5], [0.5, 0.5], [0.5, 0.5]),
        "MiddleRight": ([1.0, 0.5], [1.0, 0.5], [1.0, 0.5]),
        "BottomLeft": ([0.0, 0.0], [0.0, 0.0], [0.0, 0.0]),
        "BottomCenter": ([0.5, 0.0], [0.5, 0.0], [0.5, 0.0]),
        "BottomRight": ([1.0, 0.0], [1.0, 0.0], [1.0, 0.0]),
        "StretchFull": ([0.0, 0.0], [1.0, 1.0], [0.5, 0.5]),
    }
    explicit = nd.get("anchorPreset")
    if not explicit:
        if not is_fullscreen:
            # Children inside fixed 1:1 MiddleCenter modal shells anchor to shell TopLeft (0,1)
            explicit = "TopLeft"
        else:
            x, y, w, h = int(nd["rect"][0]), int(nd["rect"][1]), int(nd["rect"][2]), int(nd["rect"][3])
            cx = (x + w * 0.5) / max(1, mw)
            cy = (y + h * 0.5) / max(1, mh)
            v_band = "Top" if cy < 0.24 else ("Bottom" if cy > 0.72 else "Middle")
            h_band = "Left" if cx < 0.30 else ("Right" if cx > 0.70 else "Center")
            explicit = f"{v_band}{h_band}"
    amin, amax, piv = preset_map.get(explicit, preset_map["TopLeft"])
    return {
        "anchorPreset": explicit,
        "anchorMin": nd.get("anchorMin", amin),
        "anchorMax": nd.get("anchorMax", amax),
        "pivot": nd.get("pivot", piv),
        "safeAreaBound": bool(nd.get("safeAreaBound", is_fullscreen)),
    }


def extract_and_verify_screen(spec: dict[str, Any], master_root: Path = MASTER_ROOT) -> dict[str, Any]:
    """Run Xuanming 1:1 triplet generation (shell_empty + slices + layout.<orient>.json + qa_composite)."""
    screen_id = spec["screenId"]
    sdir = master_root / screen_id
    master_path = sdir / "master_approved.png"
    if not master_path.exists():
        raise FileNotFoundError(f"Missing master image: {master_path}")

    master = clean_alpha_inplace(Image.open(master_path))
    mw, mh = master.size
    # Landscape 1920x1088 -> 1920x1080 crop (top/bottom 4px); Portrait 1088x1920 -> 1080x1920 crop (left/right 4px)
    target_h = spec.get("targetHeight")
    target_w = spec.get("targetWidth")
    if target_h and mh > target_h and (mh - target_h) % 2 == 0:
        crop_y = (mh - target_h) // 2
        master = master.crop((0, crop_y, mw, crop_y + target_h))
        master_canonical = sdir / f"master_{mw}x{target_h}.png"
        master.save(master_canonical)
        master_path = master_canonical
        mw, mh = master.size
    if target_w and mw > target_w and (mw - target_w) % 2 == 0:
        crop_x = (mw - target_w) // 2
        master = master.crop((crop_x, 0, crop_x + target_w, mh))
        master_canonical = sdir / f"master_{target_w}x{mh}.png"
        master.save(master_canonical)
        master_path = master_canonical
        mw, mh = master.size

    slices_dir = sdir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build shell_empty.png starting from exact master pixels (guarantees static frame max_diff == 0)
    shell = master.copy()
    dynamic_mask = Image.new("L", (mw, mh), 0)
    dm_draw = ImageDraw.Draw(dynamic_mask)
    for clear_op in spec.get("shellClears", []):
        r = tuple(clear_op["rect"])
        x0, y0, rw, rh = r
        ckind = clear_op.get("kind", "parchment")
        if ckind in ("clear_jade", "clear_vermilion", "clear_ivory", "clear_amber", "clear_indigo"):
            sub = shell.crop((x0, y0, x0 + rw, y0 + rh))
            fk = ckind.split("_", 1)[1]
            sub_clean = clear_text_interior_eroded(
                sub,
                fill_kind=fk,
                safe_margin=tuple(clear_op.get("safeMargin", (20, 10, 20, 10))),
                erode_px=int(clear_op.get("erodePx", 2)),
            )
            shell.paste(sub_clean, (x0, y0))
        elif ckind == "clear_jade_tray":
            brgb = tuple(clear_op["baseRgb"]) if clear_op.get("baseRgb") else (36, 108, 84)
            infill_jade_tray(shell, r, feather=int(clear_op.get("feather", 6)), base_rgb=brgb)
        elif ckind == "parchment_bilinear":
            infill_shell_rect_bilinear(
                shell,
                r,
                sample_band=int(clear_op.get("sampleBand", 10)),
                feather=int(clear_op.get("feather", 12)),
            )
        else:
            frgb = tuple(clear_op["fillRgb"]) if clear_op.get("fillRgb") else None
            infill_shell_rect_parchment(
                shell,
                r,
                sample_band=int(clear_op.get("sampleBand", 8)),
                feather=int(clear_op.get("feather", 4)),
                fill_rgb=frgb,
            )
        dm_draw.rectangle([x0, y0, x0 + rw - 1, y0 + rh - 1], fill=255)

    # Restore static outer pixels explicitly (bit-exact guarantee on all pixels outside dynamic_mask)
    shell_px = shell.load()
    master_px = master.load()
    dm_px = dynamic_mask.load()
    for y in range(mh):
        for x in range(mw):
            if dm_px[x, y] == 0:
                shell_px[x, y] = master_px[x, y]

    shell_path = sdir / "shell_empty.png"
    shell.save(shell_path)

    # 2. Extract slices strictly from exact master coordinates
    slice_records: list[dict[str, Any]] = []
    slice_images: dict[str, Image.Image] = {}
    for sl in spec.get("slices", []):
        sid = sl["id"]
        x, y, rw, rh = sl["rect"]
        crop = master.crop((x, y, x + rw, y + rh))
        mode = sl.get("mode", "raw")
        if mode == "paper_cutout":
            crop = cutout_from_paper_border_flood(
                crop,
                solid_inset=tuple(sl.get("solidInset", (12, 8))),
                low_thresh=float(sl.get("lowThresh", 20.0)),
                high_thresh=float(sl.get("highThresh", 44.0)),
            )
        elif mode == "clear_jade":
            crop = cutout_from_paper_border_flood(
                crop,
                solid_inset=tuple(sl.get("solidInset", (16, 10))),
                low_thresh=float(sl.get("lowThresh", 20.0)),
                high_thresh=float(sl.get("highThresh", 44.0)),
            )
            crop = clear_text_interior_eroded(
                crop,
                fill_kind="jade",
                safe_margin=tuple(sl.get("safeMargin", (22, 10, 22, 10))),
                erode_px=int(sl.get("erodePx", 2)),
            )
        elif mode == "clear_vermilion":
            crop = cutout_from_paper_border_flood(
                crop,
                solid_inset=tuple(sl.get("solidInset", (16, 10))),
                low_thresh=float(sl.get("lowThresh", 20.0)),
                high_thresh=float(sl.get("highThresh", 44.0)),
            )
            crop = clear_text_interior_eroded(
                crop,
                fill_kind="vermilion",
                safe_margin=tuple(sl.get("safeMargin", (22, 10, 22, 10))),
                erode_px=int(sl.get("erodePx", 2)),
            )
        elif mode == "clear_ivory":
            crop = cutout_from_paper_border_flood(
                crop,
                solid_inset=tuple(sl.get("solidInset", (14, 10))),
                low_thresh=float(sl.get("lowThresh", 18.0)),
                high_thresh=float(sl.get("highThresh", 40.0)),
            )
            crop = clear_text_interior_eroded(
                crop,
                fill_kind="ivory",
                safe_margin=tuple(sl.get("safeMargin", (20, 10, 20, 10))),
                erode_px=int(sl.get("erodePx", 2)),
            )
        elif mode in ("clear_amber", "clear_indigo"):
            fk = mode.split("_", 1)[1]
            crop = cutout_from_paper_border_flood(
                crop,
                solid_inset=tuple(sl.get("solidInset", (16, 10))),
                low_thresh=float(sl.get("lowThresh", 18.0)),
                high_thresh=float(sl.get("highThresh", 42.0)),
            )
            crop = clear_text_interior_eroded(
                crop,
                fill_kind=fk,
                safe_margin=tuple(sl.get("safeMargin", (24, 12, 24, 12))),
                erode_px=int(sl.get("erodePx", 2)),
            )
        else:
            crop = clean_alpha_inplace(crop)

        # Algorithm 4: Optional Lanczos3 pre-downscale for small icons
        if sl.get("downscaleTo"):
            dw, dh = sl["downscaleTo"]
            crop = clean_alpha_inplace(crop.resize((dw, dh), Image.Resampling.LANCZOS))

        out_file = slices_dir / f"{sid}.png"
        crop.save(out_file)
        slice_images[sid] = crop
        slice_records.append({
            "id": sid,
            "file": f"slices/{sid}.png",
            "rect": [x, y, rw, rh],
            "width": crop.size[0],
            "height": crop.size[1],
            "sha256": sha256_file(out_file),
            "sliceBorder": sl.get("sliceBorder", [0, 0, 0, 0]),
        })

    # 3. Emit single-source layout.json & layout.<orientation>.json with explicit Per-UI Anchor Contract
    is_fs = bool(spec.get("isFullscreen", False))
    orientation = spec.get("orientation") or ("portrait" if mh > mw else "landscape")
    nodes_out: list[dict[str, Any]] = []
    for nd in spec.get("nodes", []):
        anc = infer_node_anchor(nd, mw, mh, is_fs)
        nodes_out.append({
            "id": nd["id"],
            "kind": nd["kind"],
            "x": int(nd["rect"][0]),
            "y": int(nd["rect"][1]),
            "w": int(nd["rect"][2]),
            "h": int(nd["rect"][3]),
            "sprite": nd.get("sprite", ""),
            "label": nd.get("label", ""),
            "fontSize": int(nd.get("fontSize", 24)),
            "colorHex": nd.get("colorHex", "#2D221C"),
            "alignment": nd.get("alignment", "MiddleCenter"),
            "preserveAspect": bool(nd.get("preserveAspect", False)),
            "padLeft": int(nd.get("padLeft", 12)),
            "anchorPreset": anc["anchorPreset"],
            "anchorMin": anc["anchorMin"],
            "anchorMax": anc["anchorMax"],
            "pivot": anc["pivot"],
            "safeAreaBound": anc["safeAreaBound"],
        })

    layout = {
        "screenId": screen_id,
        "orientation": orientation,
        "masterWidth": mw,
        "masterHeight": mh,
        "isFullscreen": is_fs,
        "rootAnchorPreset": "StretchFull" if is_fs else "MiddleCenter",
        "rootAnchorMin": [0.0, 0.0] if is_fs else [0.5, 0.5],
        "rootAnchorMax": [1.0, 1.0] if is_fs else [0.5, 0.5],
        "rootPivot": [0.5, 0.5],
        "safeAreaZone": "safe_inset" if is_fs else "modal_center",
        "masterFile": master_path.name,
        "masterSha256": sha256_file(master_path),
        "shellFile": "shell_empty.png",
        "shellSha256": sha256_file(shell_path),
        "fontFile": "Fonts/LXGWWenKaiLite-Medium.ttf",
        "slices": slice_records,
        "nodes": nodes_out,
    }
    layout_text = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    (sdir / "layout.json").write_text(layout_text, encoding="utf-8")
    (sdir / f"layout.{orientation}.json").write_text(layout_text, encoding="utf-8")

    # 4. Algorithm 5: Offline True-Font QA Composite + Static Mask max_diff == 0 assertion
    qa = shell.copy()
    qa_draw = ImageDraw.Draw(qa)
    font_cache: dict[int, ImageFont.FreeTypeFont] = {}

    def get_font(sz: int) -> ImageFont.FreeTypeFont:
        if sz not in font_cache:
            font_cache[sz] = ImageFont.truetype(str(DEFAULT_FONT), sz)
        return font_cache[sz]

    slice_modes = {sl["id"]: sl.get("mode", "raw") for sl in spec.get("slices", [])}
    for nd in nodes_out:
        sp_id = nd["sprite"]
        if sp_id and sp_id in slice_images:
            sp_img = slice_images[sp_id]
            if sp_img.size != (nd["w"], nd["h"]):
                sp_img = sp_img.resize((nd["w"], nd["h"]), Image.Resampling.LANCZOS)
            if slice_modes.get(sp_id) == "raw":
                qa.paste(sp_img, (nd["x"], nd["y"]))
            else:
                qa.alpha_composite(sp_img, (nd["x"], nd["y"]))
        txt = nd["label"]
        if txt:
            fnt = get_font(nd["fontSize"])
            hx = nd["colorHex"].lstrip("#")
            rgb = (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), 255)
            bbox = qa_draw.textbbox((0, 0), txt, font=fnt)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            align = nd["alignment"]
            if "Left" in align:
                tx = nd["x"] + int(nd.get("padLeft", 12)) - bbox[0]
            elif "Right" in align:
                tx = nd["x"] + nd["w"] - 12 - tw - bbox[0]
            else:
                tx = nd["x"] + (nd["w"] - tw) // 2 - bbox[0]
            if "Upper" in align:
                ty = nd["y"] + 8 - bbox[1]
            elif "Lower" in align:
                ty = nd["y"] + nd["h"] - 8 - th - bbox[1]
            else:
                ty = nd["y"] + (nd["h"] - th) // 2 - bbox[1]
            qa_draw.text((tx, ty), txt, font=fnt, fill=rgb)

    qa_path = sdir / "qa_composite.png"
    qa.save(qa_path)

    # Assert static region max_diff == 0 against master_approved
    qa_px = qa.load()
    max_static_diff = 0
    max_diff_xy = (-1, -1)
    static_pixels = 0
    for y in range(mh):
        for x in range(mw):
            if dm_px[x, y] != 0:
                continue
            mr, mg, mb, ma = master_px[x, y]
            if ma <= 3:
                continue
            static_pixels += 1
            qr, qg, qb, qa_a = qa_px[x, y]
            d = max(abs(mr - qr), abs(mg - qg), abs(mb - qb), abs(ma - qa_a))
            if d > max_static_diff:
                max_static_diff = d
                max_diff_xy = (x, y)

    result = {
        "screenId": screen_id,
        "size": f"{mw}x{mh}",
        "slices": len(slice_records),
        "nodes": len(nodes_out),
        "staticPixelsChecked": static_pixels,
        "staticMaxDiff": max_static_diff,
        "maxDiffXY": list(max_diff_xy),
        "pass": max_static_diff == 0,
    }
    print(json.dumps(result, ensure_ascii=False))
    if max_static_diff != 0:
        raise RuntimeError(f"Static mask diff failed for {screen_id}: max_diff={max_static_diff}")
    return result


def backfill_explicit_anchors() -> None:
    """Upgrade existing layout.json files with explicit Per-UI Anchor Contracts & layout.<orientation>.json."""
    targets = list((ROOT / "art" / "ui" / "master1to1").glob("*/layout.json"))
    targets += list((ROOT / "art" / "themes").glob("*/ui/*/layout.json"))
    targets += list((ROOT / "art" / "themes").glob("*/ui/*/*/layout.json"))
    updated = 0
    for lp in sorted(targets):
        data = json.loads(lp.read_text(encoding="utf-8"))
        mw = int(data.get("masterWidth", 1920))
        mh = int(data.get("masterHeight", 1080))
        is_fs = bool(data.get("isFullscreen", False))
        orient = data.get("orientation") or ("portrait" if mh > mw else "landscape")
        data["orientation"] = orient
        data["rootAnchorPreset"] = "StretchFull" if is_fs else "MiddleCenter"
        data["rootAnchorMin"] = [0.0, 0.0] if is_fs else [0.5, 0.5]
        data["rootAnchorMax"] = [1.0, 1.0] if is_fs else [0.5, 0.5]
        data["rootPivot"] = [0.5, 0.5]
        data["safeAreaZone"] = "safe_inset" if is_fs else "modal_center"
        for nd in data.get("nodes", []):
            tmp = {"rect": [nd["x"], nd["y"], nd["w"], nd["h"]], "anchorPreset": nd.get("anchorPreset")}
            anc = infer_node_anchor(tmp, mw, mh, is_fs)
            nd["anchorPreset"] = anc["anchorPreset"]
            nd["anchorMin"] = anc["anchorMin"]
            nd["anchorMax"] = anc["anchorMax"]
            nd["pivot"] = anc["pivot"]
            nd["safeAreaBound"] = anc["safeAreaBound"]
        txt = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        lp.write_text(txt, encoding="utf-8")
        (lp.parent / f"layout.{orient}.json").write_text(txt, encoding="utf-8")
        updated += 1
    print(f"ANCHOR_BACKFILL_OK updated={updated}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Xuanming 1:1 UI same-source slicer and QA verifier")
    parser.add_argument("--spec", help="Path to JSON slicing specification file")
    parser.add_argument("--master-root", default=str(MASTER_ROOT), help="Root directory containing <screenId>/master_approved.png")
    parser.add_argument("--backfill-anchors", action="store_true", help="Backfill explicit per-UI anchor contracts on all existing layout.json files")
    args = parser.parse_args()
    if args.backfill_anchors:
        backfill_explicit_anchors()
        return
    if not args.spec:
        raise SystemExit("Either --spec or --backfill-anchors is required.")
    mroot = Path(args.master_root)
    specs = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if isinstance(specs, dict):
        specs = [specs]
    for sp in specs:
        extract_and_verify_screen(sp, master_root=mroot)


if __name__ == "__main__":
    main()
