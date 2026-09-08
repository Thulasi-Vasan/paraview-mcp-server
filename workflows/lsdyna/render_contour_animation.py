"""Render bounded LS-DYNA d3plot contour-animation frames with ParaView."""

from __future__ import annotations

import argparse
from math import dist, sqrt
from pathlib import Path

from paraview.simple import ColorBy, GetActiveViewOrCreate, OpenDataFile, Render, SaveScreenshot, Show, WarpByVector


FIELDS = {"effective-plastic-strain": ("CELLS", "EffPlastStrn")}
CAMERAS = {"isometric", "front", "side", "top"}


def apply_camera(view, camera: str) -> None:
    poses = {
        "isometric": ([1.0 / sqrt(3)] * 3, [0.0, 0.0, 1.0]),
        "front": ([1.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
        "side": ([0.0, 1.0, 0.0], [0.0, 0.0, 1.0]),
        "top": ([0.0, 0.0, 1.0], [0.0, 1.0, 0.0]),
    }
    if camera in poses:
        axis, up = poses[camera]
        focal_point = list(view.CameraFocalPoint)
        distance_from_model = dist(view.CameraPosition, focal_point)
        view.CameraFocalPoint = focal_point
        view.CameraPosition = [focal_point[index] + axis[index] * distance_from_model for index in range(3)]
        view.CameraViewUp = up
    view.CameraParallelProjection = 1


def render_frame(reader, deformation, view, timestep: float, output: Path) -> None:
    """Advance every pipeline participant before saving this timestep's frame."""
    reader.UpdatePipeline(timestep)
    deformation.UpdatePipeline(timestep)
    view.ViewTime = timestep
    Render(view)
    SaveScreenshot(str(output), view, ImageResolution=[1280, 720])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("frames_directory", type=Path)
    parser.add_argument("--field", choices=FIELDS, required=True)
    parser.add_argument("--sample-count", type=int, required=True)
    parser.add_argument("--camera", choices=CAMERAS, default="isometric")
    arguments = parser.parse_args()
    arguments.frames_directory.mkdir(parents=True, exist_ok=True)
    reader = OpenDataFile(str(arguments.input))
    reader.UpdatePipeline()
    timesteps = list(reader.TimestepValues)
    if not timesteps:
        raise RuntimeError("No timesteps were reported by the LS-DYNA reader")
    if arguments.sample_count < len(timesteps):
        indices = [round(index * (len(timesteps) - 1) / (arguments.sample_count - 1)) for index in range(arguments.sample_count)] if arguments.sample_count > 1 else [len(timesteps) - 1]
        timesteps = [timesteps[index] for index in sorted(set(indices))]
    deformation = WarpByVector(Input=reader)
    deformation.Vectors = ["POINTS", "Deflection"]
    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize, view.Background = [1280, 720], [0.12, 0.12, 0.12]
    display = Show(deformation, view)
    ColorBy(display, FIELDS[arguments.field])
    display.RescaleTransferFunctionToDataRange(True)
    display.SetScalarBarVisibility(view, True)
    for index, timestep in enumerate(timesteps):
        if index == 0:
            view.ResetCamera()
            apply_camera(view, arguments.camera)
        render_frame(reader, deformation, view, timestep, arguments.frames_directory / f"frame_{index:04d}.png")


if __name__ == "__main__":
    main()
