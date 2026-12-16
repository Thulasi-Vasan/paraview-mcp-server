"""Quick result-preview workflow behavior."""

from pathlib import Path

import pytest


@pytest.fixture
def preview_environment(monkeypatch, tmp_path):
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
    return settings, commands


def test_preview_routes_d3plot_to_mcp_owned_renderer(monkeypatch, preview_environment):
    """A preview uses a fixed MCP renderer and returns a PNG artifact contract."""
    from paraview_mcp_server import workflows

    settings, commands = preview_environment
    d3plot = settings.input_root / "d3plot"
    d3plot.touch()
    monkeypatch.setattr(
        workflows,
        "inspect_result",
        lambda path: {
            "status": "supported",
            "input_id": "d3plot",
            "result_kind": "lsdyna-d3plot",
            "fields": [{"id": "effective-plastic-strain"}],
            "supported_actions": ["create-result-preview"],
        },
    )

    result = workflows.create_result_preview(
        d3plot, field="effective-plastic-strain", timestep=-1, camera="isometric"
    )

    assert commands[0][1].endswith("workflows/lsdyna/render_result_preview.py")
    assert result["artifacts"][0]["media_type"] == "image/png"
    assert result["artifacts"][0]["publication"]["status"] == "not-configured"


def test_preview_rejects_field_not_reported_by_inspection(monkeypatch, preview_environment):
    """The renderer never accepts an invented result-field identifier."""
    from paraview_mcp_server import workflows

    settings, commands = preview_environment
    d3plot = settings.input_root / "d3plot"
    d3plot.touch()
    monkeypatch.setattr(
        workflows,
        "inspect_result",
        lambda path: {
            "status": "supported",
            "input_id": "d3plot",
            "result_kind": "lsdyna-d3plot",
            "fields": [{"id": "effective-plastic-strain"}],
            "supported_actions": ["create-result-preview"],
        },
    )

    with pytest.raises(ValueError, match="field is not available"):
        workflows.create_result_preview(d3plot, field="invented-field", timestep=-1, camera="isometric")

    assert commands == []


def test_preview_rejects_unknown_camera_before_running_workflow(monkeypatch, preview_environment):
    """Camera selection is an allow-list, not a path into arbitrary rendering code."""
    from paraview_mcp_server import workflows

    settings, commands = preview_environment
    d3plot = settings.input_root / "d3plot"
    d3plot.touch()
    monkeypatch.setattr(
        workflows,
        "inspect_result",
        lambda path: {
            "status": "supported",
            "input_id": "d3plot",
            "result_kind": "lsdyna-d3plot",
            "fields": [{"id": "effective-plastic-strain"}],
            "supported_actions": ["create-result-preview"],
        },
    )

    with pytest.raises(ValueError, match="camera must be one of"):
        workflows.create_result_preview(d3plot, camera="from-user-code")

    assert commands == []
