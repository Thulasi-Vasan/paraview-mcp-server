"""Render an extracted ERFH5 force-versus-stroke CSV as a ParaView XY chart."""

import sys
from pathlib import Path

from paraview.simple import CSVReader, GetActiveViewOrCreate, Render, SaveScreenshot, Show


def render_chart(csv_path: Path, output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source = CSVReader(FileName=[str(csv_path)])
    source.UpdatePipeline()

    chart_view = GetActiveViewOrCreate("XYChartView")
    chart_view.ViewSize = [1200, 720]
    display = Show(source, chart_view)
    display.XArrayName = "stroke_magnitude_x"
    display.SeriesVisibility = ["force_magnitude_x", "1"]
    chart_view.ChartTitle = "Crash-box axial force vs. stroke"
    chart_view.LeftAxisTitle = "X resisting-force magnitude (result-file units)"
    chart_view.BottomAxisTitle = "X stroke magnitude (result-file units)"
    Render(chart_view)
    SaveScreenshot(str(output_path), chart_view, ImageResolution=[1200, 720])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: pvbatch render_force_stroke_chart.py input.csv output.png")
    render_chart(Path(sys.argv[1]), Path(sys.argv[2]))
