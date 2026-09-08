"""Render one converted ERFH5 state as a deformed plastic-strain image."""

from __future__ import annotations

import argparse
from math import dist, sqrt
from pathlib import Path

from paraview.simple import (
    ColorBy,
    GetActiveViewOrCreate,
    GetColorTransferFunction,
    GetOpacityTransferFunction,
    GetScalarBar,
    OpenDataFile,
    ResetCamera,
    SaveScreenshot,
    Show,
    WarpByVector,
)


FIELDS = {
    "max-plastic-strain": ("CELLS", "MaxPlasticStrain"),
    "displacement": ("POINTS", "Displacement"),
}
CAMERAS = {"isometric", "front", "side", "top"}


def surface_opacity(camera: str) -> float:
    return 0.35 if camera in {"front", "side"} else 1.0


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


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a deformed, strain-coloured converted ERFH5 VTK file.")
    parser.add_argument("input", type=Path, help="Converted VTK frame")
    parser.add_argument("output", type=Path, help="PNG image to create")
    parser.add_argument("--field", choices=FIELDS, default="max-plastic-strain")
    parser.add_argument("--camera", choices=CAMERAS, default="top")
    arguments = parser.parse_args()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)

    reader = OpenDataFile(str(arguments.input))
    reader.UpdatePipeline()
    warped_mesh = WarpByVector(Input=reader)
    warped_mesh.Vectors = ["POINTS", "Displacement"]
    warped_mesh.ScaleFactor = 1.0

    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize = [1200, 800]
    display = Show(warped_mesh, view)
    display.Opacity = surface_opacity(arguments.camera)
    display.Representation = "Surface"
    ColorBy(display, FIELDS[arguments.field])

    array_name = FIELDS[arguments.field][1]
    colour_map = GetColorTransferFunction(array_name)
    opacity_map = GetOpacityTransferFunction(array_name)
    if arguments.field == "max-plastic-strain":
        colour_map.RescaleTransferFunction(0.0, 1.3)
        opacity_map.RescaleTransferFunction(0.0, 1.3)
    else:
        display.RescaleTransferFunctionToDataRange(True)
    display.SetScalarBarVisibility(view, True)
    view.UseColorPaletteForBackground = 0
    view.Background = [1.0, 1.0, 1.0]
    view.OrientationAxesVisibility = 0
    view.CameraParallelProjection = 1
    ResetCamera(view)
    apply_camera(view, arguments.camera)
    view.CameraParallelScale *= 0.4
    scalar_bar = GetScalarBar(colour_map, view)
    scalar_bar.TitleColor = [0.0, 0.0, 0.0]
    scalar_bar.LabelColor = [0.0, 0.0, 0.0]
    view.Update()
    SaveScreenshot(str(arguments.output), view)


if __name__ == "__main__":
    main()
