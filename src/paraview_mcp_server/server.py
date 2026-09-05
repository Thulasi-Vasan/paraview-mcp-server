"""Run the local ParaView feasibility MCP server over stdio."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load local-only configuration before workflow modules read environment values.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

from .workflows import (
    create_erfh5_animation,
    create_lsdyna_animation,
    create_lsdyna_plots,
    inspect_result,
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
        return create_lsdyna_animation(Path(result_path), sample_count, fps)
    if solver == "erfh5":
        return create_erfh5_animation(Path(result_path), sample_count, fps)
    return {"status": "not_supported", "message": "solver must be 'ls-dyna' or 'erfh5'"}


@mcp.tool()
def create_force_stroke_and_energy_plots(binout_path: str) -> dict:
    """Create validated-workflow LS-DYNA binout history charts and publish final PNGs to S3 when configured."""
    from pathlib import Path

    return create_lsdyna_plots(Path(binout_path))


if __name__ == "__main__":
    mcp.run(transport="stdio")
