"""Stable capability metadata for supported solver-result inputs."""

from pathlib import Path

import pytest


@pytest.fixture
def settings_for(tmp_path):
    from paraview_mcp_server.settings import McpSettings

    input_root = tmp_path / "inputs"
    input_root.mkdir()
    return McpSettings(
        input_root=input_root,
        output_root=tmp_path / "outputs",
        pvbatch=tmp_path / "pvbatch",
    )


@pytest.fixture
def fake_metadata_probe():
    def probe(path: Path, result_kind: str) -> dict[str, object]:
        if result_kind == "lsdyna-d3plot":
            return {"cell_arrays": ["EffPlastStrn"], "timestep_count": 16}
        if result_kind == "lsdyna-binout":
            return {
                "branches": {
                    "glstat": [
                        "time",
                        "kinetic_energy",
                        "internal_energy",
                        "total_energy",
                        "external_work",
                        "energy_ratio",
                    ],
                    "secforc": ["time", "ids", "x_force"],
                    "nodout": ["time", "ids", "x_displacement"],
                }
            }
        return {"state_count": 12, "point_count": 10, "cell_count": 8}

    return probe


@pytest.mark.parametrize(
    ("name", "kind", "actions"),
    [
        ("d3plot", "lsdyna-d3plot", ["create-result-preview", "create-contour-animation"]),
        (
            "binout_matsum",
            "lsdyna-binout",
            ["create-energy-balance-plot", "create-force-stroke-plot", "export-time-history"],
        ),
        ("case.erfh5", "erfh5", ["create-result-preview", "create-contour-animation"]),
    ],
)
def test_inspection_returns_stable_kind_and_actions(
    settings_for, fake_metadata_probe, name, kind, actions
):
    """The agent receives contract identifiers, not workflow-description strings."""
    from paraview_mcp_server.inspection import inspect_result

    path = settings_for.input_root / name
    path.touch()

    result = inspect_result(path, settings_for, metadata_probe=fake_metadata_probe)

    assert result["schema_version"] == "1.0"
    assert result["result_kind"] == kind
    assert result["supported_actions"] == actions


def test_d3plot_inspection_reports_ordered_result_family(settings_for, fake_metadata_probe):
    """A base d3plot identifies its continuation files for UI context."""
    from paraview_mcp_server.inspection import inspect_result

    for name in ("d3plot", "d3plot02", "d3plot01"):
        (settings_for.input_root / name).touch()

    result = inspect_result(
        settings_for.input_root / "d3plot", settings_for, metadata_probe=fake_metadata_probe
    )

    assert result["result_set"] == ["d3plot", "d3plot01", "d3plot02"]
    assert result["fields"] == [
        {"id": "effective-plastic-strain", "label": "Effective plastic strain", "association": "cell"}
    ]


def test_binout_inspection_exposes_allowed_history_series(settings_for, fake_metadata_probe):
    """The UI must receive export choices from MCP rather than hard-code them."""
    from paraview_mcp_server.inspection import inspect_result

    path = settings_for.input_root / "binout"
    path.touch()

    result = inspect_result(path, settings_for, metadata_probe=fake_metadata_probe)

    assert result["history_series"] == [
        "global-energy", "part-energy", "section-force", "node-displacement"
    ]


def test_unsupported_input_returns_no_actions(settings_for, fake_metadata_probe):
    """Unsupported inputs cannot accidentally enable a processing operation."""
    from paraview_mcp_server.inspection import inspect_result

    path = settings_for.input_root / "notes.txt"
    path.touch()

    result = inspect_result(path, settings_for, metadata_probe=fake_metadata_probe)

    assert result["status"] == "not-supported"
    assert result["supported_actions"] == []


def test_run_json_command_parses_exactly_one_diagnostic_object(monkeypatch):
    """Diagnostic scripts communicate structured metadata rather than prose scraping."""
    from subprocess import CompletedProcess

    from paraview_mcp_server import inspection

    monkeypatch.setattr(
        inspection.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(args[0], 0, '{"timestep_count": 4}\n', ""),
    )

    assert inspection.run_json_command(["pvbatch", "inspect.py"]) == {"timestep_count": 4}


def test_workflow_inspection_delegates_to_versioned_capability_engine(
    monkeypatch, settings_for, fake_metadata_probe
):
    """The retained MCP endpoint returns the new contract rather than legacy prose routing."""
    from paraview_mcp_server import workflows

    d3plot = settings_for.input_root / "d3plot"
    d3plot.touch()
    monkeypatch.setattr(workflows, "SETTINGS", settings_for)

    result = workflows.inspect_result(d3plot, metadata_probe=fake_metadata_probe)

    assert result["schema_version"] == "1.0"
    assert result["supported_actions"] == ["create-result-preview", "create-contour-animation"]
