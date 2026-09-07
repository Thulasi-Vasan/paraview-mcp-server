"""Run the local ParaView feasibility MCP server over stdio."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load local-only configuration before workflow modules read environment values.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

from .workflows import (
    create_contour_animation as run_contour_animation,
    create_energy_balance_plot as run_energy_balance_plot,
    create_force_stroke_plot as run_force_stroke_plot,
    create_lsdyna_plots,
    create_result_preview as create_preview_workflow,
    inspect_result,
    export_time_history as run_time_history_export,
)


mcp = FastMCP("ParaView Post-Processing")


@mcp.tool()
def inspect_solver_result(result_path: str) -> dict:
    """Identify a supported LS-DYNA d3plot/binout or ERFH5 solver-result file."""
    from pathlib import Path

    return inspect_result(Path(result_path))


@mcp.tool()
def create_strain_animation(result_path: str, solver: str, sample_count: int = 24, fps: float = 10.0) -> dict:
    """Create a deformed plastic-strain GIF and optionally publish it to configured S3."""
    from pathlib import Path

    if solver == "ls-dyna":
        return run_contour_animation(
            result_path=Path(result_path),
            field="effective-plastic-strain",
            sample_count=sample_count,
            fps=fps,
        )
    if solver == "erfh5":
        return run_contour_animation(
            result_path=Path(result_path),
            field="max-plastic-strain",
            sample_count=sample_count,
            fps=fps,
        )
    return {"status": "not_supported", "message": "solver must be 'ls-dyna' or 'erfh5'"}


@mcp.tool()
def create_force_stroke_and_energy_plots(binout_path: str) -> dict:
    """Create validated-workflow LS-DYNA binout history charts and publish final PNGs to S3 when configured."""
    from pathlib import Path

    return create_lsdyna_plots(Path(binout_path))


@mcp.tool()
def create_result_preview(
    result_path: str,
    field: str | None = None,
    timestep: int = -1,
    camera: str = "isometric",
) -> dict:
    """Create a static PNG preview for an inspected supported result field."""
    return create_preview_workflow(Path(result_path), field, timestep, camera)


@mcp.tool()
def create_contour_animation(
    result_path: str,
    field: str,
    sample_count: int = 24,
    fps: float = 10.0,
    camera: str = "isometric",
) -> dict:
    """Create a bounded GIF for an inspected supported result field."""
    return run_contour_animation(
        result_path=Path(result_path),
        field=field,
        sample_count=sample_count,
        fps=fps,
        camera=camera,
    )


@mcp.tool()
def create_energy_balance_plot(binout_path: str) -> dict:
    """Create only the LS-DYNA global energy-balance PNG."""
    return run_energy_balance_plot(Path(binout_path))


@mcp.tool()
def create_force_stroke_plot(binout_path: str) -> dict:
    """Create only the LS-DYNA force-versus-stroke PNG with limitations."""
    return run_force_stroke_plot(Path(binout_path))


@mcp.tool()
def export_time_history(binout_path: str, series: str) -> dict:
    """Export one allow-listed LS-DYNA binout history series as CSV."""
    return run_time_history_export(Path(binout_path), series)


if __name__ == "__main__":
    mcp.run(transport="stdio")
