"""Render one bounded LS-DYNA d3plot preview with ParaView."""

from __future__ import annotations

import argparse
from pathlib import Path

from paraview.simple import ColorBy, GetActiveViewOrCreate, OpenDataFile, SaveScreenshot, Show, WarpByVector


FIELDS = {"effective-plastic-strain": ("CELLS", "EffPlastStrn")}
CAMERAS = {"isometric", "front", "side", "top"}


def apply_camera(view, camera: str) -> None:
    if camera == "front":
        view.CameraPosition = [1.0, 0.0, 0.0]
        view.CameraViewUp = [0.0, 0.0, 1.0]
    elif camera == "side":
        view.CameraPosition = [0.0, 1.0, 0.0]
        view.CameraViewUp = [0.0, 0.0, 1.0]
    elif camera == "top":
        view.CameraPosition = [0.0, 0.0, 1.0]
        view.CameraViewUp = [0.0, 1.0, 0.0]
    view.CameraParallelProjection = 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--field", choices=FIELDS, required=True)
    parser.add_argument("--timestep", type=int, default=-1)
    parser.add_argument("--camera", choices=CAMERAS, default="isometric")
    arguments = parser.parse_args()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)

    reader = OpenDataFile(str(arguments.input))
    if reader is None:
        raise RuntimeError(f"ParaView could not select a reader for: {arguments.input}")
    reader.UpdatePipeline()
    timesteps = list(reader.TimestepValues)
    if not timesteps:
        raise RuntimeError("No timesteps were reported by the LS-DYNA reader")
    index = arguments.timestep if arguments.timestep >= 0 else len(timesteps) - 1
    if index >= len(timesteps):
        raise ValueError("--timestep is outside the available timestep range")

    deformation = WarpByVector(Input=reader)
    deformation.Vectors = ["POINTS", "Deflection"]
    deformation.UpdatePipeline(timesteps[index])
    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize = [1280, 720]
    view.Background = [0.12, 0.12, 0.12]
    display = Show(deformation, view)
    ColorBy(display, FIELDS[arguments.field])
    display.RescaleTransferFunctionToDataRange(True)
    display.SetScalarBarVisibility(view, True)
    view.ResetCamera()
    apply_camera(view, arguments.camera)
    SaveScreenshot(str(arguments.output), view, ImageResolution=[1280, 720])


if __name__ == "__main__":
    main()
