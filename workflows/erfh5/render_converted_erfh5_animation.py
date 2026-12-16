"""Render every converted ERFH5 time state as a deformed strain PNG frame."""

from __future__ import annotations

import argparse
from pathlib import Path
from xml.etree import ElementTree

from paraview.simple import (
    ColorBy,
    GetActiveViewOrCreate,
    GetColorTransferFunction,
    GetOpacityTransferFunction,
    GetScalarBar,
    Hide,
    OpenDataFile,
    Render,
    ResetCamera,
    SaveScreenshot,
    Show,
    WarpByVector,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render ERFH5-converted PVD states to PNG frames.")
    parser.add_argument("input", type=Path, help="PVD collection created by convert_erfh5_to_vtk.py")
    parser.add_argument("frames_directory", type=Path, help="Folder in which to write frame_*.png")
    arguments = parser.parse_args()
    arguments.frames_directory.mkdir(parents=True, exist_ok=True)

    collection = ElementTree.parse(arguments.input).getroot().find("Collection")
    if collection is None:
        raise ValueError("The converted PVD file does not contain a collection")
    frame_paths = [arguments.input.parent / item.attrib["file"] for item in collection.findall("DataSet")]
    if not frame_paths:
        raise ValueError("The converted PVD file does not provide any time states")

    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize = [1200, 800]
    view.UseColorPaletteForBackground = 0
    view.Background = [1.0, 1.0, 1.0]
    view.OrientationAxesVisibility = 0
    view.CameraParallelProjection = 1
    colour_map = GetColorTransferFunction("MaxPlasticStrain")
    opacity_map = GetOpacityTransferFunction("MaxPlasticStrain")
    scalar_bar = GetScalarBar(colour_map, view)
    scalar_bar.TitleColor = [0.0, 0.0, 0.0]
    scalar_bar.LabelColor = [0.0, 0.0, 0.0]

    for frame_index, frame_path in enumerate(frame_paths):
        reader = OpenDataFile(str(frame_path))
        warped_mesh = WarpByVector(Input=reader)
        warped_mesh.Vectors = ["POINTS", "Displacement"]
        warped_mesh.ScaleFactor = 1.0
        display = Show(warped_mesh, view)
        display.Representation = "Surface"
        ColorBy(display, ("CELLS", "MaxPlasticStrain"))
        # Each newly loaded legacy VTK frame can reset ParaView's colour map.
        # Keep one engineering scale across the entire animation.
        colour_map.RescaleTransferFunction(0.0, 1.3)
        opacity_map.RescaleTransferFunction(0.0, 1.3)
        display.SetScalarBarVisibility(view, True)
        if frame_index == 0:
            ResetCamera(view)
            view.CameraParallelScale *= 0.4
        Render(view)
        SaveScreenshot(str(arguments.frames_directory / f"frame_{frame_index:04d}.png"), view)
        Hide(warped_mesh, view)


if __name__ == "__main__":
    main()
