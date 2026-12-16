"""Separated LS-DYNA binout history products."""

import pytest


@pytest.fixture
def history_environment(monkeypatch, tmp_path):
    from paraview_mcp_server import workflows
    from paraview_mcp_server.settings import McpSettings

    input_root = tmp_path / "inputs"
    input_root.mkdir()
    settings = McpSettings(input_root, tmp_path / "outputs", tmp_path / "pvbatch")
    commands: list[list[str]] = []
    monkeypatch.setattr(workflows, "SETTINGS", settings)
    monkeypatch.setattr(workflows, "OUTPUT_ROOT", settings.output_root)
    monkeypatch.setattr(workflows, "PVBATCH", settings.pvbatch)
    monkeypatch.setattr(workflows, "run_command", commands.append)
    monkeypatch.setattr(
        workflows,
        "publish_artifact",
        lambda artifact, key: {"status": "not_configured", "s3_uri": None, "url": None},
    )
    monkeypatch.setattr(
        workflows,
        "inspect_result",
        lambda path: {
            "status": "supported",
            "input_id": "binout",
            "result_kind": "lsdyna-binout",
            "fields": [],
            "supported_actions": [
                "create-energy-balance-plot",
                "create-force-stroke-plot",
                "export-time-history",
            ],
            "validation_notes": ["Technical-feasibility output only."],
        },
    )
    return settings, commands


def test_energy_plot_runs_only_energy_extraction_and_rendering(history_environment):
    """An energy request does not generate force-versus-stroke work or artifacts."""
    from paraview_mcp_server import workflows

    settings, commands = history_environment
    binout = settings.input_root / "binout"
    binout.touch()

    result = workflows.create_energy_balance_plot(binout)

    assert "--product" in commands[0]
    assert commands[0][commands[0].index("--product") + 1] == "energy"
    assert all("force" not in " ".join(command) for command in commands)
    assert result["artifacts"][0]["id"] == "energy-balance"


def test_force_stroke_result_discloses_selection_and_warning(monkeypatch, history_environment):
    """Force/stroke carries algorithmic selection metadata and explicit limitations."""
    from paraview_mcp_server import workflows

    settings, commands = history_environment
    binout = settings.input_root / "binout"
    binout.touch()
    monkeypatch.setattr(
        workflows,
        "read_history_metadata",
        lambda path: {"section_id": 1, "node_id": 155424, "source_branches": ["secforc", "nodout"]},
    )

    result = workflows.create_force_stroke_plot(binout)

    assert commands[0][commands[0].index("--product") + 1] == "force"
    assert result["metadata"]["section_id"] == 1
    assert result["metadata"]["node_id"] == 155424
    assert any("unvalidated" in note.lower() for note in result["validation_notes"])


def test_time_history_export_rejects_unapproved_series(history_environment):
    """Callers cannot request arbitrary binout branches or arrays."""
    from paraview_mcp_server import workflows

    settings, commands = history_environment
    binout = settings.input_root / "binout"
    binout.touch()

    with pytest.raises(ValueError, match="series must be one of"):
        workflows.export_time_history(binout, series="arbitrary-array")

    assert commands == []
