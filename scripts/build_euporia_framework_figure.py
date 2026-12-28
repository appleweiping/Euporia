#!/usr/bin/env python3
r"""Build publication-ready 300-DPI `assets/euporia-framework.png` (`20_Euporia` GitHub README)
from the native AI-generated diagram (`assets/euporia_native_image_base.jpg`),
applying only the 2 verified surgical glyph polishes from the 200%-zoomed dual audit
while keeping all 8 dashed borders, arrows, charts, formulas, and clean regions 100% untouched:
1. Stage 2 `Bilingual 5-Field Scorer` -> `Query q` pill: convert the undotted `'I'` in
   `(Stems + CJK BIgrams)` at `x=590.5..593.8, y=541..552` into a crisp dotted lowercase `'i'`
   (`(Stems + CJK Bigrams)`) using the exact native pill background color.
2. Top-left `Unverified Supply Chain` callout -> `Bash(*)` icon badge: replace the fused `+`-like
   symbol at `x=154..162, y=303..312` with a crisp 4x anti-aliased 6-spoke wildcard asterisk `*`.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


REPO = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO / "assets"
BASE_IMG = ASSETS_DIR / "euporia_native_image_base.jpg"
ARTIFACT_SRC = Path(
    r"C:\Users\admin\.gemini\antigravity\brain\e05f6ee8-fddd-49b5-879a-f350b17af9cd\euporia_github_framework_v2_1798443746708.jpg"
)


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not BASE_IMG.exists() and ARTIFACT_SRC.exists():
        shutil.copy2(ARTIFACT_SRC, BASE_IMG)
    if not BASE_IMG.exists():
        raise FileNotFoundError(f"Missing native base image: {BASE_IMG}")

    raw_im = Image.open(BASE_IMG).convert("RGB")
    arr = np.asarray(raw_im).copy()
    mx = arr.max(axis=2).astype(np.int32)
    mn = arr.min(axis=2).astype(np.int32)
    arr[(mn >= 249) & ((mx - mn) <= 4)] = 255

    # Sample exact native pill background colors locally
    cjk_bg = tuple(int(v) for v in np.median(arr[526:534, 505:525].reshape(-1, 3), axis=0))
    bash_bg = tuple(int(v) for v in np.median(arr[303:306, 126:132].reshape(-1, 3), axis=0))

    canvas = Image.fromarray(arr)
    aa = 4

    # 1. Surgical dotted lowercase `'i'` in `Bigrams` (`'I'` at `x=591..592, y=544..553`, x-height `y=547..553`)
    ix0, iy0, ix1, iy1 = 590, 543, 594, 554
    ipw, iph = ix1 - ix0, iy1 - iy0
    i_sub = canvas.crop((ix0, iy0, ix1, iy1)).resize((ipw * aa, iph * aa), Image.Resampling.LANCZOS)
    idraw = ImageDraw.Draw(i_sub)
    # Carve clean gap separating top dot (`y=543.8..545.2`) from x-height stem (`y=546.9..553.2`)
    idraw.rectangle(
        [(0.2 * aa, (545.2 - iy0) * aa), (3.8 * aa, (546.8 - iy0) * aa)],
        fill=cjk_bg,
    )
    # Reinforce crisp dot at `x=590.9..592.4, y=543.8..545.1`
    idraw.rectangle(
        [((590.9 - ix0) * aa, (543.8 - iy0) * aa), ((592.4 - ix0) * aa, (545.1 - iy0) * aa)],
        fill=(28, 35, 44),
    )
    canvas.paste(i_sub.resize((ipw, iph), Image.Resampling.LANCZOS), (ix0, iy0))

    # 2. Surgical 6-spoke wildcard asterisk `*` inside `Bash(*)` (`x=159..164, y=306..314`, between `(` at 157 and `)` at 165)
    bx0, by0, bx1, by1 = 159, 306, 164, 314
    bpw, bph = bx1 - bx0, by1 - by0
    b_hi = Image.new("RGB", (bpw * aa, bph * aa), bash_bg)
    bdraw = ImageDraw.Draw(b_hi)
    bcx, bcy = (161.3 - bx0) * aa, (309.7 - by0) * aa
    r_ast = 2.45 * aa
    for deg in (90, 30, 150):
        rad = math.radians(deg)
        dx, dy = r_ast * math.cos(rad), r_ast * math.sin(rad)
        bdraw.line([(bcx - dx, bcy - dy), (bcx + dx, bcy + dy)], fill=(28, 35, 44), width=int(1.1 * aa))
    canvas.paste(b_hi.resize((bpw, bph), Image.Resampling.LANCZOS), (bx0, by0))

    # Clean 2x publication upscale (2688 x 1512 @ 300 DPI)
    out_w, out_h = canvas.width * 2, canvas.height * 2
    hi_im = canvas.resize((out_w, out_h), Image.Resampling.LANCZOS)
    hi_im = hi_im.filter(ImageFilter.UnsharpMask(radius=0.9, percent=75, threshold=3))

    hi_arr = np.asarray(hi_im).copy()
    mx = hi_arr.max(axis=2).astype(np.int32)
    mn = hi_arr.min(axis=2).astype(np.int32)
    hi_arr[(mn >= 250) & ((mx - mn) <= 4)] = 255
    final_im = Image.fromarray(hi_arr)

    dpi = 300
    out_png = ASSETS_DIR / "euporia-framework.png"
    final_im.save(out_png, format="PNG", optimize=True, dpi=(dpi, dpi))
    print(f"Saved polished native Euporia 20 GitHub framework: {out_png} ({final_im.size} @ {dpi} DPI)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
