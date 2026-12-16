"""Command-construction behavior for MCP-owned ParaView workflows."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest


class LsDynaAnimationCommandTest(unittest.TestCase):
    def test_animation_uses_mcp_owned_renderer_and_forwards_fps(self):
        """A renderer path escaping this repository or a dropped FPS must fail."""
        from paraview_mcp_server import workflows

        commands: list[list[str]] = []
        with tempfile.TemporaryDirectory() as directory:
            d3plot = Path(directory) / "d3plot"
            d3plot.touch()
            from paraview_mcp_server.settings import McpSettings

            settings = McpSettings(
                input_root=Path(directory),
                output_root=Path(directory) / "outputs",
                pvbatch=Path(directory) / "pvbatch",
            )

            with patch.object(workflows, "SETTINGS", settings), patch.object(
                workflows, "OUTPUT_ROOT", settings.output_root
            ), patch.object(
                workflows, "run_command", side_effect=commands.append
            ), patch.object(
                workflows,
                "publish_artifact",
                return_value={"status": "not_configured", "s3_uri": None, "url": None},
            ):
                workflows.create_lsdyna_animation(d3plot, max_frames=1, fps=12.5)

        self.assertTrue(commands[0][1].endswith("workflows/lsdyna/render_effective_plastic_strain.py"))
        self.assertEqual(commands[1][-1], "12.5")


def test_animation_rejects_result_outside_configured_input_root(monkeypatch, tmp_path):
    """Workflow entry points cannot bypass the MCP-owned input-root boundary."""
    from paraview_mcp_server import workflows
    from paraview_mcp_server.settings import McpSettings

    input_root = tmp_path / "inputs"
    input_root.mkdir()
    outside_d3plot = tmp_path / "d3plot"
    outside_d3plot.touch()
    settings = McpSettings(
        input_root=input_root,
        output_root=tmp_path / "outputs",
        pvbatch=tmp_path / "pvbatch",
    )
    monkeypatch.setattr(workflows, "SETTINGS", settings, raising=False)
    monkeypatch.setattr(workflows, "OUTPUT_ROOT", settings.output_root)
    monkeypatch.setattr(workflows, "run_command", lambda command: None)
    monkeypatch.setattr(
        workflows,
        "publish_artifact",
        lambda artifact, key: {"status": "not-configured", "s3_uri": None, "url": None},
    )

    with pytest.raises(ValueError, match="outside configured input root"):
        workflows.create_lsdyna_animation(outside_d3plot, max_frames=1)


def test_animation_uses_result_kind_not_legacy_workflow_description(monkeypatch, tmp_path):
    """Processing routing remains independent from presentation-only workflow text."""
    from paraview_mcp_server import workflows
    from paraview_mcp_server.settings import McpSettings

    d3plot = tmp_path / "inputs" / "d3plot"
    d3plot.parent.mkdir()
    d3plot.touch()
    settings = McpSettings(d3plot.parent, tmp_path / "outputs", tmp_path / "pvbatch")
    monkeypatch.setattr(workflows, "SETTINGS", settings)
    monkeypatch.setattr(workflows, "OUTPUT_ROOT", settings.output_root)
    monkeypatch.setattr(workflows, "run_command", lambda command: None)
    monkeypatch.setattr(
        workflows,
        "publish_artifact",
        lambda artifact, key: {"status": "not-configured", "s3_uri": None, "url": None},
    )
    monkeypatch.setattr(
        workflows,
        "identify_solver_result",
        lambda path: (_ for _ in ()).throw(AssertionError("legacy workflow text was used")),
        raising=False,
    )

    result = workflows.create_lsdyna_animation(d3plot, max_frames=1)

    assert result["solver"] == "ls-dyna"


if __name__ == "__main__":
    unittest.main()
