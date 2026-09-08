"""Render bounded converted-ERFH5 contour-animation frames with ParaView."""

from __future__ import annotations

import argparse
from math import dist, sqrt
from pathlib import Path
from xml.etree import ElementTree

from paraview.simple import ColorBy, GetActiveViewOrCreate, Hide, OpenDataFile, Render, SaveScreenshot, Show, WarpByVector


FIELDS = {"max-plastic-strain": ("CELLS", "MaxPlasticStrain"), "displacement": ("POINTS", "Displacement")}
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("frames_directory", type=Path)
    parser.add_argument("--field", choices=FIELDS, required=True)
    parser.add_argument("--camera", choices=CAMERAS, default="top")
    arguments = parser.parse_args()
    arguments.frames_directory.mkdir(parents=True, exist_ok=True)
    collection = ElementTree.parse(arguments.input).getroot().find("Collection")
    if collection is None:
        raise ValueError("The converted PVD file does not contain a collection")
    frames = [arguments.input.parent / item.attrib["file"] for item in collection.findall("DataSet")]
    if not frames:
        raise ValueError("The converted PVD file does not provide any time states")
    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize, view.Background = [1200, 800], [1.0, 1.0, 1.0]
    for index, frame in enumerate(frames):
        reader = OpenDataFile(str(frame))
        warped = WarpByVector(Input=reader)
        warped.Vectors = ["POINTS", "Displacement"]
        display = Show(warped, view)
        display.Opacity = surface_opacity(arguments.camera)
        ColorBy(display, FIELDS[arguments.field])
        display.RescaleTransferFunctionToDataRange(True)
        display.SetScalarBarVisibility(view, True)
        if index == 0:
            view.ResetCamera()
            apply_camera(view, arguments.camera)
        Render(view)
        SaveScreenshot(str(arguments.frames_directory / f"frame_{index:04d}.png"), view)
        Hide(warped, view)


if __name__ == "__main__":
    main()
