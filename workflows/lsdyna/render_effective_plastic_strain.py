"""Render LS-DYNA effective-plastic-strain frames with ParaView pvbatch.

Run in Ubuntu WSL:
    pvbatch render_effective_plastic_strain.py /path/to/d3plot /path/to/output
"""

import argparse
from pathlib import Path

from paraview.simple import (
    ColorBy,
    GetActiveViewOrCreate,
    GetAnimationScene,
    OpenDataFile,
    Render,
    SaveScreenshot,
    Show,
    WarpByVector,
)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Render effective-plastic-strain frames from an LS-DYNA d3plot file."
    )
    parser.add_argument("d3plot", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Render only the first N timesteps; use for fast validation.",
    )
    return parser.parse_args()


def render(d3plot_path, output_dir, max_frames=None):
    if not d3plot_path.is_file():
        raise FileNotFoundError(f"d3plot file not found: {d3plot_path}")
    if max_frames is not None and max_frames < 1:
        raise ValueError("--max-frames must be at least 1")

    output_dir.mkdir(parents=True, exist_ok=True)
    reader = OpenDataFile(str(d3plot_path))
    if reader is None:
        raise RuntimeError(f"ParaView could not select a reader for: {d3plot_path}")
    reader.UpdatePipeline()

    deformation = WarpByVector(Input=reader)
    deformation.Vectors = ["POINTS", "Deflection"]
    deformation.ScaleFactor = 1.0
    deformation.UpdatePipeline()

    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize = [1280, 720]
    view.Background = [0.12, 0.12, 0.12]
    display = Show(deformation, view)
    ColorBy(display, ("CELLS", "EffPlastStrn"))
    display.RescaleTransferFunctionToDataRange(True)
    display.SetScalarBarVisibility(view, True)
    view.ResetCamera()

    scene = GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    timesteps = list(reader.TimestepValues)
    if max_frames is not None:
        timesteps = timesteps[:max_frames]
    if not timesteps:
        raise RuntimeError("No timesteps were reported by the LS-DYNA reader")

    for index, timestep in enumerate(timesteps):
        scene.AnimationTime = timestep
        deformation.UpdatePipeline(timestep)
        Render(view)
        SaveScreenshot(
            str(output_dir / f"frame_{index:04d}.png"),
            view,
            ImageResolution=[1280, 720],
        )

    SaveScreenshot(
        str(output_dir / "final_state.png"),
        view,
        ImageResolution=[1280, 720],
    )
    print(f"Rendered {len(timesteps)} frame(s) to: {output_dir}")


if __name__ == "__main__":
    arguments = parse_arguments()
    render(arguments.d3plot, arguments.output_dir, arguments.max_frames)
