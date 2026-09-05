"""Assemble numbered PNG frames into an animated GIF using Pillow."""

import argparse
from pathlib import Path

from PIL import Image


def parse_arguments():
    parser = argparse.ArgumentParser(description="Assemble frame_*.png files into a GIF.")
    parser.add_argument("frames_dir", type=Path)
    parser.add_argument("output_gif", type=Path)
    parser.add_argument("--fps", type=float, default=10.0)
    return parser.parse_args()


def assemble(frames_dir, output_gif, fps=10.0):
    if fps <= 0:
        raise ValueError("--fps must be greater than zero")

    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise FileNotFoundError(f"No frame_*.png files found in: {frames_dir}")

    output_gif.parent.mkdir(parents=True, exist_ok=True)
    images = []
    try:
        for frame in frames:
            with Image.open(frame) as image:
                images.append(image.convert("P", palette=Image.Palette.ADAPTIVE))

        images[0].save(
            output_gif,
            save_all=True,
            append_images=images[1:],
            duration=round(1000 / fps),
            loop=0,
            optimize=False,
        )
    finally:
        for image in images:
            image.close()

    print(f"Assembled {len(frames)} frame(s) into: {output_gif}")


if __name__ == "__main__":
    arguments = parse_arguments()
    assemble(arguments.frames_dir, arguments.output_gif, arguments.fps)
