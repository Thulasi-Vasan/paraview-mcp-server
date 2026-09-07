"""Render bounded converted-ERFH5 contour-animation frames with ParaView."""

from __future__ import annotations

import argparse
from pathlib import Path
from xml.etree import ElementTree

from paraview.simple import ColorBy, GetActiveViewOrCreate, Hide, OpenDataFile, Render, SaveScreenshot, Show, WarpByVector


FIELDS = {"max-plastic-strain": ("CELLS", "MaxPlasticStrain"), "displacement": ("POINTS", "Displacement")}
CAMERAS = {"isometric", "front", "side", "top"}


def apply_camera(view, camera: str) -> None:
    if camera == "front":
        view.CameraPosition, view.CameraViewUp = [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]
    elif camera == "side":
        view.CameraPosition, view.CameraViewUp = [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]
    elif camera == "top":
        view.CameraPosition, view.CameraViewUp = [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]
    view.CameraParallelProjection = 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("frames_directory", type=Path)
    parser.add_argument("--field", choices=FIELDS, required=True)
    parser.add_argument("--camera", choices=CAMERAS, default="isometric")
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
