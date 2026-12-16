"""Bounded, field-aware contour-animation behavior."""

import pytest


@pytest.fixture
def animation_environment(monkeypatch, tmp_path):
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


@pytest.mark.parametrize("sample_count", [0, 121])
def test_contour_animation_bounds_frame_count(animation_environment, sample_count):
    """Frame requests stay bounded before any solver workflow starts."""
    from paraview_mcp_server import workflows

    settings, commands = animation_environment
    d3plot = settings.input_root / "d3plot"
    d3plot.touch()

    with pytest.raises(ValueError, match="sample_count must be between 1 and 120"):
        workflows.create_contour_animation(
            d3plot, field="effective-plastic-strain", sample_count=sample_count
        )

    assert commands == []


def test_contour_animation_routes_d3plot_to_mcp_renderer(monkeypatch, animation_environment):
    """A supported field produces a GIF contract through fixed renderer scripts."""
    from paraview_mcp_server import workflows

    settings, commands = animation_environment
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
            "supported_actions": ["create-contour-animation"],
            "validation_notes": ["Technical-feasibility output only."],
        },
    )

    result = workflows.create_contour_animation(
        d3plot, field="effective-plastic-strain", sample_count=16, fps=8.0, camera="side"
    )

    assert commands[0][1].endswith("workflows/lsdyna/render_contour_animation.py")
    assert commands[1][1].endswith("workflows/assemble_gif.py")
    assert result["action_id"] == "create-contour-animation"
    assert result["artifacts"][0]["media_type"] == "image/gif"
    assert result["effective_parameters"] == {
        "field": "effective-plastic-strain",
        "sample_count": 16,
        "fps": 8.0,
        "camera": "side",
    }


def test_contour_animation_defaults_to_top_camera(monkeypatch, animation_environment):
    """Unspecified views use the useful top-down contour framing."""
    from paraview_mcp_server import workflows

    settings, commands = animation_environment
    d3plot = settings.input_root / "d3plot"
    d3plot.touch()
    monkeypatch.setattr(
        workflows,
        "inspect_result",
        lambda path: {
            "status": "supported", "input_id": "d3plot", "result_kind": "lsdyna-d3plot",
            "fields": [{"id": "effective-plastic-strain"}], "supported_actions": ["create-contour-animation"],
            "validation_notes": [],
        },
    )

    result = workflows.create_contour_animation(d3plot, field="effective-plastic-strain")

    assert commands[0][-1] == "top"
    assert result["effective_parameters"]["camera"] == "top"


def test_legacy_strain_tool_delegates_to_contour_animation(monkeypatch):
    """Existing callers retain a working strain-animation entry point."""
    from paraview_mcp_server import server

    calls: list[dict[str, object]] = []
    monkeypatch.setattr(
        server,
        "run_contour_animation",
        lambda **kwargs: calls.append(kwargs) or {"status": "complete"},
    )

    result = server.create_strain_animation("/inputs/d3plot", "ls-dyna", 16, 8.0)

    assert result == {"status": "complete"}
    assert calls[0]["field"] == "effective-plastic-strain"
    assert calls[0]["sample_count"] == 16
