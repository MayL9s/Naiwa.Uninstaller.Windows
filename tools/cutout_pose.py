"""把单张白底姿势图抠成角色帧，对齐到 126x158 画布的脚底基线。"""

from __future__ import annotations

import argparse
from pathlib import Path

import cutout_lib as lib

SRC = Path(__file__).resolve().parent.parent / "assets_src"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--height", type=int, default=lib.REF_HEIGHT)
    args = parser.parse_args()

    frame = lib.place(lib.alpha_crop(lib.matte(Path(args.source))), args.height)
    out = SRC / args.target
    frame.save(out)
    print(f"saved {out} bbox={frame.getchannel('A').getbbox()} size={frame.size}")


if __name__ == "__main__":
    main()
