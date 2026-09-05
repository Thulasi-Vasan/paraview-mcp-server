"""MCP tool definitions for headless solver-result post-processing."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("ParaView Solver Post-Processing")


@mcp.tool()
def inspect_solver_result(result_path: str) -> dict[str, str]:
    """Inspect a solver-result file and report its supported workflow."""
    raise NotImplementedError(f"Inspection workflow has not been extracted: {Path(result_path)}")


@mcp.tool()
def create_strain_animation(
    result_path: str,
    solver: str,
    sample_count: int = 24,
    fps: float = 10.0,
) -> dict[str, str]:
    """Create a strain animation from an LS-DYNA or ERFH5 result file."""
    raise NotImplementedError(
        f"Animation workflow has not been extracted for {solver}: {Path(result_path)}"
    )


@mcp.tool()
def create_force_stroke_and_energy_plots(binout_path: str) -> dict[str, str]:
    """Create force-versus-stroke and energy-balance plots from LS-DYNA binout."""
    raise NotImplementedError(f"Plot workflow has not been extracted: {Path(binout_path)}")


if __name__ == "__main__":
    mcp.run()
