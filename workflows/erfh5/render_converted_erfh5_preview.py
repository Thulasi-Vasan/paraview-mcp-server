"""Render one converted ERFH5 state as a deformed plastic-strain image."""

from __future__ import annotations

import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a deformed, strain-coloured converted ERFH5 VTK file.")
    parser.add_argument("input", type=Path, help="Converted VTK frame")
    parser.add_argument("output", type=Path, help="PNG image to create")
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
    display.Representation = "Surface"
    ColorBy(display, ("CELLS", "MaxPlasticStrain"))

    colour_map = GetColorTransferFunction("MaxPlasticStrain")
    opacity_map = GetOpacityTransferFunction("MaxPlasticStrain")
    colour_map.RescaleTransferFunction(0.0, 1.3)
    opacity_map.RescaleTransferFunction(0.0, 1.3)
    display.SetScalarBarVisibility(view, True)
    view.UseColorPaletteForBackground = 0
    view.Background = [1.0, 1.0, 1.0]
    view.OrientationAxesVisibility = 0
    view.CameraParallelProjection = 1
    ResetCamera(view)
    view.CameraParallelScale *= 0.4
    scalar_bar = GetScalarBar(colour_map, view)
    scalar_bar.TitleColor = [0.0, 0.0, 0.0]
    scalar_bar.LabelColor = [0.0, 0.0, 0.0]
    view.Update()
    SaveScreenshot(str(arguments.output), view)


if __name__ == "__main__":
    main()
