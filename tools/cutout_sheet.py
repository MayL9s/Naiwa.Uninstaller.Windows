"""把四视图那一张切成四帧（正 / 左 / 背 / 右），用来做原地转圈。"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import cutout_lib as lib

SRC = Path(__file__).resolve().parent.parent / "assets_src"
# 标题文字在图片底部，切图时先把它排除在外
TEXT_TOP = 612


def column_ranges(mask: np.ndarray, min_width: int = 40) -> list[tuple[int, int]]:
    band = mask[:TEXT_TOP, :]
    occupied = band.sum(axis=0) > 2
    ranges: list[tuple[int, int]] = []
    start = None
    for index, value in enumerate(occupied):
        if value and start is None:
            start = index
        elif not value and start is not None:
            ranges.append((start, index - 1))
            start = None
    if start is not None:
        ranges.append((start, len(occupied) - 1))
    return [item for item in ranges if item[1] - item[0] + 1 >= min_width]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("--out", default="Spin")
    parser.add_argument("--height", type=int, default=lib.REF_HEIGHT)
    args = parser.parse_args()

    rgb = np.asarray(Image.open(args.source).convert("RGB")).astype(np.int16)
    mask = lib.alpha_mask(rgb)
    spans = column_ranges(mask)
    if len(spans) != 4:
        raise SystemExit(f"预期 4 个视图，实际切出 {len(spans)} 个：{spans}")

    target = SRC / args.out
    target.mkdir(parents=True, exist_ok=True)
    padding = 6
    for index, (x0, x1) in enumerate(spans):
        left = max(0, x0 - padding)
        right = min(rgb.shape[1], x1 + padding)
        patch = rgb[:, left:right].astype(np.uint8)
        piece = lib.matte_array(patch)
        frame = lib.place(lib.alpha_crop(piece), args.height)
        name = f"spin_{index:03d}.png"
        frame.save(target / name)
        box = frame.getchannel("A").getbbox()
        print(f"{name}: 源列 {x0}-{x1} → bbox {box}")


if __name__ == "__main__":
    main()
