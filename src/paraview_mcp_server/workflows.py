"""Thin, reproducible wrappers around the existing ParaView PoC scripts."""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from collections.abc import Callable
from pathlib import Path

from .contracts import ActionResult, Artifact, Publication, ResultKind, model_dict
from .inspection import identify_result, inspect_result as inspect_capabilities
from .storage import publish_artifact
from .settings import McpSettings, validate_input_file


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = PROJECT_ROOT / "workflows"
SETTINGS = McpSettings.from_environment()
OUTPUT_ROOT = SETTINGS.output_root
PVBATCH = SETTINGS.pvbatch
CAMERAS = {"isometric", "front", "side", "top"}
HISTORY_SERIES = {"global-energy", "part-energy", "section-force", "node-displacement"}


def run_command(command: list[str]) -> None:
    """Run one existing workflow command and make failures useful in Inspector."""
    completed = subprocess.run(command, cwd=PROJECT_ROOT, text=True, capture_output=True, check=False)
    if completed.returncode:
        detail = completed.stderr.strip() or completed.stdout.strip() or "no process output"
        raise RuntimeError(f"Workflow command failed ({completed.returncode}): {detail}")


def _input_file(path: str | Path) -> Path:
    return validate_input_file(Path(path), SETTINGS.input_root)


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


def _contract_publication(artifact: Path, publication_key: str) -> Publication:
    publication = publish_artifact(artifact, publication_key)
    status = str(publication["status"]).replace("_", "-")
    return Publication(
        status=status,
        s3_uri=publication.get("s3_uri"),
        url=publication.get("url"),
    )


def inspect_result(
    input_path: Path,
    *,
    metadata_probe: Callable[[Path, ResultKind], dict[str, object]] | None = None,
) -> dict[str, object]:
    """Return contract-versioned capabilities for a configured local input."""
    return inspect_capabilities(input_path, SETTINGS, metadata_probe=metadata_probe)


def create_result_preview(
    result_path: Path,
    field: str | None = None,
    timestep: int = -1,
    camera: str = "isometric",
) -> dict[str, object]:
    """Create a bounded static PNG preview of an inspected result field."""
    if camera not in CAMERAS:
        raise ValueError("camera must be one of: isometric, front, side, top")
    if timestep < -1:
        raise ValueError("timestep must be -1 or a non-negative index")

    input_file = _input_file(result_path)
    inspection = inspect_result(input_file)
    if inspection["status"] != "supported" or "create-result-preview" not in inspection["supported_actions"]:
        raise ValueError("result does not support a static preview")
    available_fields = [str(item["id"]) for item in inspection["fields"]]
    selected_field = field or (available_fields[0] if available_fields else None)
    if selected_field not in available_fields:
        raise ValueError("field is not available for this result")

    run_dir = _run_directory("result_preview")
    output = run_dir / "result_preview.png"
    result_kind = inspection["result_kind"]
    if result_kind == "lsdyna-d3plot":
        run_command(
            [
                str(PVBATCH),
                str(SCRIPTS / "lsdyna" / "render_result_preview.py"),
                str(input_file),
                str(output),
                "--field",
                selected_field,
                "--timestep",
                str(timestep),
                "--camera",
                camera,
            ]
        )
    elif result_kind == "erfh5":
        states = run_dir / "states"
        run_command(
            [
                sys.executable,
                str(SCRIPTS / "erfh5" / "convert_erfh5_to_vtk.py"),
                str(input_file),
                str(states),
                "--state-count",
                "1",
            ]
        )
        run_command(
            [
                str(PVBATCH),
                str(SCRIPTS / "erfh5" / "render_converted_erfh5_preview.py"),
                str(states / "frame_0000.vtk"),
                str(output),
                "--field",
                selected_field,
                "--camera",
                camera,
            ]
        )
    else:  # Inspection allow-list makes this defensive branch unreachable.
        raise ValueError("result does not support a static preview")

    return model_dict(
        ActionResult(
            run_id=run_dir.name,
            status="complete",
            input_id=str(inspection["input_id"]),
            action_id="create-result-preview",
            effective_parameters={"field": selected_field, "timestep": timestep, "camera": camera},
            artifacts=[
                Artifact(
                    id="result-preview",
                    label="Result preview",
                    media_type="image/png",
                    local_path=str(output),
                    publication=_contract_publication(output, f"previews/{run_dir.name}/{output.name}"),
                )
            ],
            validation_notes=list(inspection.get("validation_notes", [])),
        )
    )


def create_contour_animation(
    result_path: Path,
    field: str,
    sample_count: int = 24,
    fps: float = 10.0,
    camera: str = "isometric",
) -> dict[str, object]:
    """Create a bounded GIF contour animation for an inspected result field."""
    if not 1 <= sample_count <= 120:
        raise ValueError("sample_count must be between 1 and 120")
    if not 0 < fps <= 60:
        raise ValueError("fps must be between 0 and 60")
    if camera not in CAMERAS:
        raise ValueError("camera must be one of: isometric, front, side, top")

    input_file = _input_file(result_path)
    inspection = inspect_result(input_file)
    if inspection["status"] != "supported" or "create-contour-animation" not in inspection["supported_actions"]:
        raise ValueError("result does not support a contour animation")
    available_fields = [str(item["id"]) for item in inspection["fields"]]
    if field not in available_fields:
        raise ValueError("field is not available for this result")

    run_dir = _run_directory("contour_animation")
    frames = run_dir / "frames"
    gif = run_dir / "contour_animation.gif"
    result_kind = inspection["result_kind"]
    if result_kind == "lsdyna-d3plot":
        run_command(
            [
                str(PVBATCH),
                str(SCRIPTS / "lsdyna" / "render_contour_animation.py"),
                str(input_file),
                str(frames),
                "--field",
                field,
                "--sample-count",
                str(sample_count),
                "--camera",
                camera,
            ]
        )
    elif result_kind == "erfh5":
        states = run_dir / "states"
        run_command(
            [
                sys.executable,
                str(SCRIPTS / "erfh5" / "convert_erfh5_to_vtk.py"),
                str(input_file),
                str(states),
                "--state-count",
                str(sample_count),
            ]
        )
        run_command(
            [
                str(PVBATCH),
                str(SCRIPTS / "erfh5" / "render_contour_animation.py"),
                str(states / "series.pvd"),
                str(frames),
                "--field",
                field,
                "--camera",
                camera,
            ]
        )
    else:  # Inspection allow-list makes this defensive branch unreachable.
        raise ValueError("result does not support a contour animation")
    run_command([sys.executable, str(SCRIPTS / "assemble_gif.py"), str(frames), str(gif), "--fps", str(fps)])

    return model_dict(
        ActionResult(
            run_id=run_dir.name,
            status="complete",
            input_id=str(inspection["input_id"]),
            action_id="create-contour-animation",
            effective_parameters={
                "field": field,
                "sample_count": sample_count,
                "fps": fps,
                "camera": camera,
            },
            artifacts=[
                Artifact(
                    id="contour-animation",
                    label="Contour animation",
                    media_type="image/gif",
                    local_path=str(gif),
                    publication=_contract_publication(gif, f"animations/{run_dir.name}/{gif.name}"),
                )
            ],
            validation_notes=list(inspection.get("validation_notes", [])),
        )
    )


def read_history_metadata(path: Path) -> dict[str, object]:
    """Read extractor metadata that describes branch and selection provenance."""
    with path.open(encoding="utf-8") as metadata_file:
        payload = json.load(metadata_file)
    if not isinstance(payload, dict):
        raise RuntimeError("History extractor metadata must be a JSON object")
    return payload


def _history_input(binout_path: Path, action: str) -> tuple[Path, dict[str, object]]:
    input_file = _input_file(binout_path)
    inspection = inspect_result(input_file)
    if inspection["status"] != "supported" or inspection["result_kind"] != "lsdyna-binout":
        raise ValueError("history tools require an LS-DYNA binout file")
    if action not in inspection["supported_actions"]:
        raise ValueError(f"result does not support {action}")
    return input_file, inspection


def _history_result(
    *,
    run_dir: Path,
    input_id: str,
    action_id: str,
    artifact: Path,
    artifact_id: str,
    label: str,
    media_type: str,
    validation_notes: list[str],
    metadata: dict[str, object] | None = None,
) -> dict[str, object]:
    return model_dict(
        ActionResult(
            run_id=run_dir.name,
            status="complete",
            input_id=input_id,
            action_id=action_id,
            artifacts=[
                Artifact(
                    id=artifact_id,
                    label=label,
                    media_type=media_type,
                    local_path=str(artifact),
                    publication=_contract_publication(artifact, f"histories/{run_dir.name}/{artifact.name}"),
                )
            ],
            metadata=metadata or {},
            validation_notes=validation_notes,
        )
    )


def create_energy_balance_plot(binout_path: Path) -> dict[str, object]:
    """Create only the global energy-balance PNG from a supported binout."""
    input_file, inspection = _history_input(binout_path, "create-energy-balance-plot")
    run_dir, csv_dir = _run_directory("energy_balance"), None
    csv_dir = run_dir / "csv"
    csv_path = csv_dir / "energy_balance.csv"
    output = run_dir / "energy_balance.png"
    run_command([sys.executable, str(SCRIPTS / "lsdyna" / "extract_binout_histories.py"), str(input_file), str(csv_dir), "--product", "energy"])
    run_command([str(PVBATCH), str(SCRIPTS / "lsdyna" / "render_binout_charts.py"), str(csv_path), str(output), "--chart-id", "energy-balance"])
    notes = list(inspection.get("validation_notes", []))
    notes.append("Energy definitions and result-file units require engineering confirmation.")
    return _history_result(
        run_dir=run_dir,
        input_id=str(inspection["input_id"]),
        action_id="create-energy-balance-plot",
        artifact=output,
        artifact_id="energy-balance",
        label="Energy balance",
        media_type="image/png",
        validation_notes=notes,
    )


def create_force_stroke_plot(binout_path: Path) -> dict[str, object]:
    """Create only the force-versus-stroke PNG with explicit limitations."""
    input_file, inspection = _history_input(binout_path, "create-force-stroke-plot")
    run_dir, csv_dir = _run_directory("force_stroke"), None
    csv_dir = run_dir / "csv"
    csv_path = csv_dir / "force_vs_stroke.csv"
    metadata_path = csv_dir / "force_vs_stroke.metadata.json"
    output = run_dir / "force_vs_stroke.png"
    run_command([sys.executable, str(SCRIPTS / "lsdyna" / "extract_binout_histories.py"), str(input_file), str(csv_dir), "--product", "force"])
    run_command([str(PVBATCH), str(SCRIPTS / "lsdyna" / "render_binout_charts.py"), str(csv_path), str(output), "--chart-id", "force-stroke"])
    metadata = read_history_metadata(metadata_path)
    notes = list(inspection.get("validation_notes", []))
    notes.append("Unvalidated force-versus-stroke: section/node selection is algorithmic, units are not normalized, and magnitude removes sign.")
    return _history_result(
        run_dir=run_dir,
        input_id=str(inspection["input_id"]),
        action_id="create-force-stroke-plot",
        artifact=output,
        artifact_id="force-stroke",
        label="Force versus stroke",
        media_type="image/png",
        validation_notes=notes,
        metadata=metadata,
    )


def export_time_history(binout_path: Path, series: str) -> dict[str, object]:
    """Export one allow-listed binout history series as CSV."""
    if series not in HISTORY_SERIES:
        choices = ", ".join(sorted(HISTORY_SERIES))
        raise ValueError(f"series must be one of: {choices}")
    input_file, inspection = _history_input(binout_path, "export-time-history")
    run_dir, csv_dir = _run_directory("time_history"), None
    csv_dir = run_dir / "csv"
    output = csv_dir / f"{series}.csv"
    run_command([sys.executable, str(SCRIPTS / "lsdyna" / "extract_binout_histories.py"), str(input_file), str(csv_dir), "--product", "series", "--series", series])
    return _history_result(
        run_dir=run_dir,
        input_id=str(inspection["input_id"]),
        action_id="export-time-history",
        artifact=output,
        artifact_id=series,
        label=series.replace("-", " ").title(),
        media_type="text/csv",
        validation_notes=list(inspection.get("validation_notes", [])),
        metadata={"series": series},
    )


def create_lsdyna_animation(d3plot_path: Path, max_frames: int = 24, fps: float = 10.0) -> dict[str, object]:
    input_file = _input_file(d3plot_path)
    if identify_result(input_file) != "lsdyna-d3plot":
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
    if identify_result(input_file) != "erfh5":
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
    if identify_result(input_file) != "lsdyna-binout":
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
