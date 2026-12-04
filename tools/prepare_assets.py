"""把 110x158 的原始帧重采样成 3 倍高清帧。

关键点：
1. 先按 alpha 预乘再做 Lanczos，避免透明像素的黑色混进边缘；
2. 放大后对 alpha 做轻微高斯模糊，抹掉放大产生的阶梯感；
3. 只对 RGB 做轻锐化补细节，不锐化 alpha，否则锯齿会更明显。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets_src"
OUT = ROOT / "assets"
SCALE = 3

FRAMES = ["idle.png", "mouth.png", "chew.png", "swallow.png", "point.png", "cheer.png"]
DIRS = ["Walk", "Run", "Laugh", "Spin"]


def resize_premultiplied(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    image = image.convert("RGBA")
    arr = np.asarray(image).astype(np.float32) / 255.0
    alpha = arr[..., 3]

    channels = []
    for index in range(3):
        premultiplied = arr[..., index] * alpha
        channel = Image.fromarray(premultiplied, mode="F").resize(
            size, Image.Resampling.LANCZOS
        )
        channels.append(np.asarray(channel, dtype=np.float32))

    alpha_small = np.asarray(
        Image.fromarray(alpha, mode="F").resize(size, Image.Resampling.LANCZOS),
        dtype=np.float32,
    )

    height, width = size[1], size[0]
    out = np.zeros((height, width, 4), dtype=np.float32)
    safe = np.where(alpha_small > 1e-4, alpha_small, 1.0)
    for index in range(3):
        out[..., index] = np.clip(channels[index] / safe, 0.0, 1.0)
    out[..., 3] = np.clip(alpha_small, 0.0, 1.0)

    return Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGBA")


def smooth_edges(image: Image.Image) -> Image.Image:
    """放大后的轮廓会有阶梯，alpha 轻微模糊能把它抹平；锐化只加在 RGB 上。"""
    alpha = image.getchannel("A").filter(ImageFilter.GaussianBlur(0.8))
    rgb = (
        image.convert("RGB")
        .filter(ImageFilter.UnsharpMask(radius=1.2, percent=35, threshold=2))
        .convert("RGBA")
    )
    rgb.putalpha(alpha)
    return rgb


def convert(source: Path, target: Path) -> None:
    image = Image.open(source).convert("RGBA")
    width, height = image.size
    big = resize_premultiplied(image, (width * SCALE, height * SCALE))
    big = smooth_edges(big)
    target.parent.mkdir(parents=True, exist_ok=True)
    big.save(target, optimize=True)


def main() -> None:
    count = 0
    for name in FRAMES:
        convert(SRC / name, OUT / name)
        count += 1
    for directory in DIRS:
        for source in sorted((SRC / directory).glob("*.png")):
            convert(source, OUT / directory / source.name)
            count += 1
    total = sum(path.stat().st_size for path in OUT.rglob("*.png"))
    print(f"converted {count} frames, png total {total / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
