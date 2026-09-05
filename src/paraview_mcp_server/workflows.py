"""Thin, reproducible wrappers around the existing ParaView PoC scripts."""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

from .storage import publish_artifact


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = PROJECT_ROOT / "workflows"
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "mcp_server"
PVBATCH = Path(os.environ.get(
    "PARAVIEW_MCP_PVBATCH",
    "/home/sasuke/apps/ParaView-6.1.1-MPI-Linux-Python3.12-x86_64/bin/pvbatch",
))


def run_command(command: list[str]) -> None:
    """Run one existing workflow command and make failures useful in Inspector."""
    completed = subprocess.run(command, cwd=PROJECT_ROOT, text=True, capture_output=True, check=False)
    if completed.returncode:
        detail = completed.stderr.strip() or completed.stdout.strip() or "no process output"
        raise RuntimeError(f"Workflow command failed ({completed.returncode}): {detail}")


def _input_file(path: str | Path) -> Path:
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Solver-result file not found: {resolved}")
    return resolved


def _run_directory(workflow: str) -> Path:
    path = OUTPUT_ROOT / workflow / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path


def _result(artifact: Path, publication_key: str, **details: object) -> dict[str, object]:
    publication = publish_artifact(artifact, publication_key)
    return {
        "status": "complete",
        "artifact_local_path": str(artifact),
        "publication": publication,
        "validation_note": "Technical-feasibility output only; confirm engineering locations, units, signs, and result definitions before design use.",
        **details,
    }


def identify_solver_result(input_path: Path) -> dict[str, str]:
    """Identify the result types exposed by this proof-of-concept."""
    name = input_path.name.lower()
    suffix = input_path.suffix.lower()
    if suffix == ".erfh5":
        return {"solver": "erfh5", "workflow": "conversion before ParaView animation"}
    if name.startswith("d3plot") or suffix == ".d3plot":
        return {"solver": "ls-dyna", "workflow": "native ParaView animation"}
    if name.startswith("binout"):
        return {"solver": "ls-dyna", "workflow": "binout extraction before ParaView plots"}
    return {"solver": "unknown", "workflow": "not supported by this PoC"}


def inspect_result(input_path: Path) -> dict[str, object]:
    path = _input_file(input_path)
    result = identify_solver_result(path)
    if result["solver"] == "unknown":
        return {"status": "not_supported", "input_path": str(path), **result}
    return {
        "status": "supported",
        "input_path": str(path),
        "file_size_bytes": path.stat().st_size,
        **result,
        "validation_note": "Support indicates technical workflow coverage, not engineering validation.",
    }


def create_lsdyna_animation(d3plot_path: Path, max_frames: int = 24, fps: float = 10.0) -> dict[str, object]:
    input_file = _input_file(d3plot_path)
    if identify_solver_result(input_file)["workflow"] != "native ParaView animation":
        raise ValueError("create_lsdyna_animation requires an LS-DYNA d3plot file")
    if max_frames < 1:
        raise ValueError("max_frames must be at least 1")
    if fps <= 0:
        raise ValueError("fps must be greater than zero")
    run_dir = _run_directory("lsdyna_strain_animation")
    frames = run_dir / "frames"
    gif = run_dir / "strain_animation.gif"
    run_command([str(PVBATCH), str(SCRIPTS / "lsdyna" / "render_effective_plastic_strain.py"), str(input_file), str(frames), "--max-frames", str(max_frames)])
    run_command([sys.executable, str(SCRIPTS / "assemble_gif.py"), str(frames), str(gif), "--fps", str(fps)])
    return _result(gif, f"lsdyna/animations/{run_dir.name}/{gif.name}", solver="ls-dyna", frames_requested=max_frames)


def create_erfh5_animation(erfh5_path: Path, state_count: int = 24, fps: float = 10.0) -> dict[str, object]:
    input_file = _input_file(erfh5_path)
    if identify_solver_result(input_file)["solver"] != "erfh5":
        raise ValueError("create_erfh5_animation requires an ERFH5 result file")
    if state_count < 1:
        raise ValueError("state_count must be at least 1")
    if fps <= 0:
        raise ValueError("fps must be greater than zero")
    run_dir = _run_directory("erfh5_strain_animation")
    states, frames, gif = run_dir / "states", run_dir / "frames", run_dir / "strain_animation.gif"
    run_command([sys.executable, str(SCRIPTS / "erfh5" / "convert_erfh5_to_vtk.py"), str(input_file), str(states), "--state-count", str(state_count)])
    run_command([str(PVBATCH), str(SCRIPTS / "erfh5" / "render_converted_erfh5_animation.py"), str(states / "series.pvd"), str(frames)])
    run_command([sys.executable, str(SCRIPTS / "assemble_gif.py"), str(frames), str(gif), "--fps", str(fps)])
    return _result(gif, f"erfh5/animations/{run_dir.name}/{gif.name}", solver="erfh5", states_requested=state_count)


def create_lsdyna_plots(binout_path: Path) -> dict[str, object]:
    input_file = _input_file(binout_path)
    if identify_solver_result(input_file)["workflow"] != "binout extraction before ParaView plots":
        raise ValueError("create_lsdyna_plots requires an LS-DYNA binout file")
    run_dir, csv_dir = _run_directory("lsdyna_history_plots"), None
    csv_dir = run_dir / "csv"
    run_command([sys.executable, str(SCRIPTS / "lsdyna" / "extract_binout_histories.py"), str(input_file), str(csv_dir)])
    run_command([str(PVBATCH), str(SCRIPTS / "lsdyna" / "render_binout_charts.py"), str(csv_dir / "energy_balance.csv"), str(csv_dir / "force_vs_stroke.csv"), str(run_dir)])
    energy = run_dir / "energy_balance_paraview.png"
    force = run_dir / "force_vs_stroke_paraview.png"
    return {
        "status": "complete",
        "energy_balance": _result(energy, f"lsdyna/plots/{run_dir.name}/{energy.name}", plot="energy_balance"),
        "force_vs_stroke": _result(force, f"lsdyna/plots/{run_dir.name}/{force.name}", plot="force_vs_stroke"),
        "validation_note": "The current force-versus-stroke selection requires engineering confirmation of section/node location, units, and sign convention.",
    }
