"""白底渲染图 → 角色帧的公共流程。

给 cutout_pose（单张姿势）和 cutout_sheet（多视图切分）共用：
白底取 alpha、填内部空洞、只留最大连通块、羽化、反预乘去白边，
最后按身高和脚底基线对齐到 126x158 的画布。
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

CANVAS_W, CANVAS_H = 126, 158
REF_HEIGHT = 142
REF_BOTTOM = 146
REF_CENTER_X = 63


def alpha_mask(rgb: np.ndarray, threshold: int = 236) -> np.ndarray:
    return ~(rgb >= threshold).all(axis=2)


def outside_mask(mask: np.ndarray) -> np.ndarray:
    """从边界外泛洪，标记「能从外面走到的背景」。"""
    h, w = mask.shape
    outside = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    def push(y: int, x: int) -> None:
        if 0 <= y < h and 0 <= x < w and not mask[y, x] and not outside[y, x]:
            outside[y, x] = True
            queue.append((y, x))

    for x in range(w):
        push(0, x)
        push(h - 1, x)
    for y in range(h):
        push(y, 0)
        push(y, w - 1)

    while queue:
        y, x = queue.popleft()
        push(y + 1, x)
        push(y - 1, x)
        push(y, x + 1)
        push(y, x - 1)
    return outside


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """把角色内部的空白也补上（高光、反光都算身体）。"""
    return mask | ~outside_mask(mask)


def fill_small_holes(mask: np.ndarray, max_area: int = 6000) -> np.ndarray:
    """只补小洞：腿间那种能看见背景的大口子要留透明。"""
    holes = (~mask) & ~outside_mask(mask)
    if not holes.any():
        return mask
    filled = mask.copy()
    h, w = holes.shape
    seen = np.zeros_like(holes)
    for sy, sx in zip(*np.nonzero(holes)):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        cells: list[tuple[int, int]] = []
        while stack:
            y, x = stack.pop()
            cells.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and holes[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(cells) <= max_area:
            for y, x in cells:
                filled[y, x] = True
    return filled


def largest_component(mask: np.ndarray) -> np.ndarray:
    """4 邻域标记，留下面积最大的块；四分之一降采样再标，快很多。"""
    small = mask[::4, ::4]
    h, w = small.shape
    seen = np.zeros((h, w), dtype=bool)
    best: list[tuple[int, int]] = []
    best_size = 0
    for sy in range(h):
        for sx in range(w):
            if not small[sy, sx] or seen[sy, sx]:
                continue
            stack = [(sy, sx)]
            seen[sy, sx] = True
            cells: list[tuple[int, int]] = []
            while stack:
                y, x = stack.pop()
                cells.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and small[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(cells) > best_size:
                best_size = len(cells)
                best = cells
    keep = np.zeros((h, w), dtype=bool)
    for y, x in best:
        keep[y, x] = True
    keep = np.repeat(np.repeat(keep, 4, axis=0), 4, axis=1)
    pad_h = max(0, mask.shape[0] - keep.shape[0])
    pad_w = max(0, mask.shape[1] - keep.shape[1])
    keep = np.pad(keep, ((0, pad_h), (0, pad_w)), constant_values=False)
    return mask & keep[: mask.shape[0], : mask.shape[1]]


def cutout(path: Path, threshold: int = 236) -> Image.Image:
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    return cutout_from_array(rgb, threshold)


def cutout_from_array(
    rgb: np.ndarray, threshold: int = 236, max_hole: int | None = 6000
) -> Image.Image:
    rgb = rgb.astype(np.int16)
    base = largest_component(fill_holes(alpha_mask(rgb, threshold)))
    if max_hole is not None:
        base = fill_small_holes(largest_component(alpha_mask(rgb, threshold)), max_hole)
        base = largest_component(base)
    mask = base

    rgba = np.dstack([rgb.astype(np.uint8), (mask * 255).astype(np.uint8)])
    image = Image.fromarray(rgba, "RGBA")
    image.putalpha(image.getchannel("A").filter(ImageFilter.GaussianBlur(0.8)))
    arr = np.asarray(image).astype(np.float32)
    a = arr[..., 3:4] / 255.0
    safe = np.where(a > 0.02, a, 1.0)
    arr[..., :3] = np.clip((arr[..., :3] - 255.0 * (1.0 - a)) / safe, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def alpha_crop(image: Image.Image) -> Image.Image:
    box = image.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
    return image.crop(box) if box else image


def place(
    character: Image.Image,
    height: int = REF_HEIGHT,
    baseline: int = REF_BOTTOM,
    center_x: int = REF_CENTER_X,
) -> Image.Image:
    scale = height / character.height
    sized = character.resize(
        (max(1, round(character.width * scale)), height), Image.Resampling.LANCZOS
    )
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    canvas.alpha_composite(sized, (center_x - sized.width // 2, baseline - sized.height))
    return canvas


def drop_ground_shadow(
    image: Image.Image, band: float = 0.18, sat_max: float = 0.07, lum_min: float = 0.80
) -> Image.Image:
    """脚底下那圈浅灰投影：只在画面底部一带把「中性且很亮」的像素抹掉。"""
    arr = np.asarray(image).astype(np.float32)
    height = arr.shape[0]
    if height < 8:
        return image
    rgb = arr[..., :3] / 255.0
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = np.where(mx > 0.01, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
    lum = rgb.mean(axis=2)
    kill = (sat < sat_max) & (lum > lum_min)
    kill[: int(height * (1.0 - band)), :] = False
    arr[..., 3] = np.where(kill, 0.0, arr[..., 3])
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def pose_frame(path: Path, height: int = REF_HEIGHT) -> Image.Image:
    return place(alpha_crop(cutout(path)), height)


def cutout_color(
    path: Path,
    sat_threshold: float = 0.10,
    dark_lum: float = 0.45,
    max_hole: int = 4000,
) -> Image.Image:
    """背景不是纯白（浅灰渐变、带影棚阴影）时用这个：按饱和度 + 暗部取角色。"""
    rgb = np.asarray(Image.open(path).convert("RGB"))
    data = rgb.astype(np.float32) / 255.0
    mx = data.max(axis=2)
    mn = data.min(axis=2)
    sat = np.where(mx > 0.01, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
    lum = data.mean(axis=2)
    mask = (sat > sat_threshold) | (lum < dark_lum)
    mask = largest_component(fill_small_holes(mask, max_hole))

    rgba = np.dstack([rgb, (mask * 255).astype(np.uint8)])
    image = Image.fromarray(rgba, "RGBA")
    image.putalpha(image.getchannel("A").filter(ImageFilter.GaussianBlur(0.8)))
    arr = np.asarray(image).astype(np.float32)
    a = arr[..., 3:4] / 255.0
    safe = np.where(a > 0.02, a, 1.0)
    arr[..., :3] = np.clip((arr[..., :3] - 255.0 * (1.0 - a)) / safe, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def _erode(mask: np.ndarray, radius: int) -> np.ndarray:
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            out &= np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
    return out


def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    return ~_erode(~mask, radius)


def matte(
    path: Path,
    sat_threshold: float = 0.06,
    dark_lum: float = 0.55,
    shrink: int = 2,
) -> Image.Image:
    """软边抠图：轮廓内侧实心，交界一圈用饱和度估 alpha，再反预乘去掉白边。"""
    return matte_array(np.asarray(Image.open(path).convert("RGB")), sat_threshold, dark_lum, shrink)


def matte_array(
    rgb: np.ndarray,
    sat_threshold: float = 0.06,
    dark_lum: float = 0.55,
    shrink: int = 2,
) -> Image.Image:
    rgb = rgb.astype(np.uint8)
    data = rgb.astype(np.float32) / 255.0
    mx = data.max(axis=2)
    mn = data.min(axis=2)
    sat = np.where(mx > 0.01, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
    lum = data.mean(axis=2)

    solid = (sat > sat_threshold) | (lum < dark_lum)
    solid = largest_component(fill_small_holes(solid, 6000))

    inner = _erode(solid, shrink)
    band = _dilate(solid, shrink) & ~inner
    soft = np.clip((sat - 0.02) / 0.45, 0.0, 1.0)
    alpha = np.where(inner, 1.0, np.where(band, soft, 0.0)).astype(np.float32)

    # 边缘羽化 0.6px，避免锯齿
    alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), "L").filter(
        ImageFilter.GaussianBlur(0.6)
    )
    alpha = np.asarray(alpha_img).astype(np.float32) / 255.0

    a = alpha[..., None]
    safe = np.where(a > 0.02, a, 1.0)
    color = np.clip((rgb.astype(np.float32) - 255.0 * (1.0 - a)) / safe, 0, 255)
    rgba = np.dstack([color, alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")
