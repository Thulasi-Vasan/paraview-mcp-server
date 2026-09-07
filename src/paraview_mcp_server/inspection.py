"""Capability inspection for the supported local solver-result inputs."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

from lasso.dyna import Binout

from .contracts import FieldInfo, InspectionResponse, ResultKind, model_dict
from .settings import McpSettings, validate_input_file


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIAGNOSTICS = PROJECT_ROOT / "workflows" / "diagnostics"

_D3PLOT_FIELDS = {
    "effplaststrn": FieldInfo(
        id="effective-plastic-strain",
        label="Effective plastic strain",
        association="cell",
    ),
}
_ERFH5_FIELDS = [
    FieldInfo(id="max-plastic-strain", label="Maximum plastic strain", association="cell"),
    FieldInfo(id="displacement", label="Displacement", association="point"),
]
_ENERGY_REQUIREMENTS = {
    "time",
    "kinetic_energy",
    "internal_energy",
    "total_energy",
    "external_work",
    "energy_ratio",
}
_FORCE_STROKE_REQUIREMENTS = {
    "secforc": {"time", "ids", "x_force"},
    "nodout": {"time", "ids", "x_displacement"},
}
HISTORY_SERIES = (
    "global-energy",
    "part-energy",
    "section-force",
    "node-displacement",
)


def identify_result(path: Path) -> ResultKind | None:
    """Classify only the three solver-result forms covered by this PoC."""
    name = path.name.lower()
    if path.suffix.lower() == ".erfh5":
        return "erfh5"
    if name.startswith("d3plot") or path.suffix.lower() == ".d3plot":
        return "lsdyna-d3plot"
    if name.startswith("binout"):
        return "lsdyna-binout"
    return None


def run_json_command(command: list[str]) -> dict[str, object]:
    """Run a read-only diagnostic script that emits one JSON object."""
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    if completed.returncode:
        raise RuntimeError(f"Diagnostic command failed with exit code {completed.returncode}")
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError("Diagnostic command did not return JSON metadata") from error
    if not isinstance(payload, dict):
        raise RuntimeError("Diagnostic command must return one JSON object")
    return payload


def _d3plot_family(path: Path) -> list[str]:
    """Return the base d3plot and numbered continuations in natural order."""
    base = path.parent / "d3plot"
    if not base.is_file():
        return [path.name]
    members = [candidate for candidate in path.parent.glob("d3plot*") if candidate.is_file()]
    return [candidate.name for candidate in sorted(members, key=lambda candidate: candidate.name)]


def _default_metadata_probe(path: Path, result_kind: ResultKind, settings: McpSettings) -> dict[str, object]:
    if result_kind == "lsdyna-d3plot":
        return run_json_command(
            [str(settings.pvbatch), str(DIAGNOSTICS / "inspect_d3plot.py"), str(path), "--json-output"]
        )
    if result_kind == "lsdyna-binout":
        binout = Binout(str(path))
        return {"branches": {branch: list(binout.read(branch)) for branch in binout.read()}}
    return run_json_command(
        [str(settings.pvbatch), str(DIAGNOSTICS / "inspect_erfh5.py"), str(path), "--json-output"]
    )


def _d3plot_fields(metadata: dict[str, object]) -> list[FieldInfo]:
    raw_names = [
        *[str(name) for name in metadata.get("point_arrays", [])],
        *[str(name) for name in metadata.get("cell_arrays", [])],
    ]
    fields: list[FieldInfo] = []
    for name in raw_names:
        field = _D3PLOT_FIELDS.get(name.lower())
        if field is not None and field not in fields:
            fields.append(field)
    return fields


def _binout_actions(metadata: dict[str, object]) -> list[str]:
    branches = metadata.get("branches", {})
    if not isinstance(branches, dict):
        return []
    glstat = {str(name) for name in branches.get("glstat", [])}
    secforc = {str(name) for name in branches.get("secforc", [])}
    nodout = {str(name) for name in branches.get("nodout", [])}
    actions: list[str] = []
    if _ENERGY_REQUIREMENTS <= glstat:
        actions.append("create-energy-balance-plot")
    if _FORCE_STROKE_REQUIREMENTS["secforc"] <= secforc and _FORCE_STROKE_REQUIREMENTS["nodout"] <= nodout:
        actions.append("create-force-stroke-plot")
    if actions:
        actions.append("export-time-history")
    return actions


def inspect_result(
    path: Path,
    settings: McpSettings,
    *,
    metadata_probe: Callable[[Path, ResultKind], dict[str, object]] | None = None,
) -> dict[str, object]:
    """Return a strict inspection contract for one local solver-result input."""
    input_path = validate_input_file(path, settings.input_root)
    input_id = str(input_path.relative_to(settings.input_root))
    result_kind = identify_result(input_path)
    if result_kind is None:
        return model_dict(
            InspectionResponse(
                status="not-supported",
                input_id=input_id,
                display_name=input_path.name,
                validation_notes=["This file type is not supported by the current technical-feasibility PoC."],
            )
        )

    probe = metadata_probe or (lambda candidate, kind: _default_metadata_probe(candidate, kind, settings))
    metadata = probe(input_path, result_kind)
    if result_kind == "lsdyna-d3plot":
        fields = _d3plot_fields(metadata)
        actions = ["create-result-preview", "create-contour-animation"]
        result_set = _d3plot_family(input_path)
        solver = "ls-dyna"
    elif result_kind == "lsdyna-binout":
        fields = []
        actions = _binout_actions(metadata)
        history_series = list(HISTORY_SERIES) if "export-time-history" in actions else []
        result_set = [input_path.name]
        solver = "ls-dyna"
    else:
        fields = _ERFH5_FIELDS
        actions = ["create-result-preview", "create-contour-animation"]
        history_series = []
        result_set = [input_path.name]
        solver = "erfh5"

    if result_kind == "lsdyna-d3plot":
        history_series = []

    notes = ["Technical-feasibility output only; confirm engineering result definitions before design use."]
    if result_kind == "lsdyna-binout" and "create-force-stroke-plot" in actions:
        notes.append("Force-versus-stroke locations, units, sign conventions, and time bases require engineering confirmation.")
    return model_dict(
        InspectionResponse(
            status="supported",
            input_id=input_id,
            display_name=input_path.name,
            solver=solver,
            result_kind=result_kind,
            result_set=result_set,
            fields=fields,
            timestep_count=metadata.get("timestep_count") or metadata.get("state_count"),
            supported_actions=actions,
            history_series=history_series,
            validation_notes=notes,
        )
    )
