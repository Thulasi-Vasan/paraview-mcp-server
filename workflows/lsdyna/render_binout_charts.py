"""Render LS-DYNA binout CSV histories as ParaView charts."""

from __future__ import annotations

import sys
from pathlib import Path

from paraview.simple import CSVReader, CreateView, Render, SaveScreenshot, Show


def render_chart(csv_path: Path, output_path: Path, x_array: str, series: list[str], title: str, y_title: str) -> None:
    source = CSVReader(FileName=[str(csv_path)])
    source.UpdatePipeline()
    view = CreateView("XYChartView")
    view.ViewSize = [1200, 720]
    view.ChartTitle = title
    view.BottomAxisTitle = x_array.replace("_", " ")
    view.LeftAxisTitle = y_title
    display = Show(source, view)
    display.XArrayName = x_array
    display.SeriesVisibility = [item for series_name in series for item in (series_name, "1")]
    Render(view)
    SaveScreenshot(str(output_path), view, ImageResolution=[1200, 720])


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit("Usage: pvbatch render_binout_charts.py energy.csv force_stroke.csv output_directory")
    energy_csv, force_csv, output_directory = map(Path, sys.argv[1:])
    output_directory.mkdir(parents=True, exist_ok=True)
    render_chart(
        energy_csv,
        output_directory / "energy_balance_paraview.png",
        "time",
        ["kinetic_energy", "internal_energy", "total_energy", "external_work"],
        "LS-DYNA global energy history",
        "Energy (result-file units)",
    )
    render_chart(
        force_csv,
        output_directory / "force_vs_stroke_paraview.png",
        "stroke_magnitude_x",
        ["force_magnitude_x"],
        "LS-DYNA section force vs. selected-node stroke",
        "X force magnitude (result-file units)",
    )


if __name__ == "__main__":
    main()
