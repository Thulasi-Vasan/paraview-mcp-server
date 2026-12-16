"""Local-only configuration and input-boundary enforcement."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PVBATCH = Path(
    "/home/sasuke/apps/ParaView-6.1.1-MPI-Linux-Python3.12-x86_64/bin/pvbatch"
)


@dataclass(frozen=True)
class McpSettings:
    """Resolved paths used by MCP-owned local workflows."""

    input_root: Path
    output_root: Path
    pvbatch: Path

    @classmethod
    def from_environment(cls) -> "McpSettings":
        """Build settings from local environment variables without creating paths."""
        return cls(
            input_root=Path(
                os.environ.get("PARAVIEW_MCP_INPUT_ROOT", PROJECT_ROOT / "inputs")
            ).expanduser().resolve(),
            output_root=Path(
                os.environ.get(
                    "PARAVIEW_MCP_OUTPUT_ROOT", PROJECT_ROOT / "outputs" / "mcp_server"
                )
            ).expanduser().resolve(),
            pvbatch=Path(os.environ.get("PARAVIEW_MCP_PVBATCH", DEFAULT_PVBATCH))
            .expanduser()
            .resolve(),
        )


def validate_input_file(path: Path, input_root: Path) -> Path:
    """Resolve and allow only an existing regular file below the configured root."""
    root = input_root.expanduser().resolve(strict=True)
    resolved = path.expanduser().resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise ValueError("solver-result path is outside configured input root")
    if not resolved.is_file():
        raise FileNotFoundError(f"Solver-result file not found: {resolved}")
    return resolved
