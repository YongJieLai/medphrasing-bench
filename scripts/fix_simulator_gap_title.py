#!/usr/bin/env python3
"""Replace the over-broad title in fig_simulator_gap with a scoped claim.

Input is a 300-dpi rendering of the original figure. The schematic itself is
unchanged; only the title inside the top rounded panel is replaced.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_PNG = ROOT / "docs" / "afg_nature_restyle" / "fig_simulator_gap.png"
OUT_PDF = ROOT / "latex_acl_v2" / "figs" / "fig_simulator_gap.pdf"
TITLE = "(a) Without an explicit phrasing channel: disclosure is invariant"
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True,
                        help="300-dpi PNG rendering of the original fig_simulator_gap.pdf")
    args = parser.parse_args()
    image = Image.open(args.input).convert("RGB")
    draw = ImageDraw.Draw(image)
    width, _ = image.size
    draw.rectangle((40, 27, width - 40, 88), fill="white")
    font = ImageFont.truetype(FONT, 31)
    draw.text((width // 2, 56), TITLE, font=font, fill="#111111", anchor="mm")
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT_PNG, dpi=(300, 300))
    image.save(OUT_PDF, "PDF", resolution=300.0)
    print(f"wrote {OUT_PNG}")
    print(f"wrote {OUT_PDF}")


if __name__ == "__main__":
    main()
