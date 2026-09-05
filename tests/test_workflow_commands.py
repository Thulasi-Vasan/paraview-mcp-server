"""Command-construction behavior for MCP-owned ParaView workflows."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class LsDynaAnimationCommandTest(unittest.TestCase):
    def test_animation_uses_mcp_owned_renderer_and_forwards_fps(self):
        """A renderer path escaping this repository or a dropped FPS must fail."""
        from paraview_mcp_server import workflows

        commands: list[list[str]] = []
        with tempfile.TemporaryDirectory() as directory:
            d3plot = Path(directory) / "d3plot"
            d3plot.touch()

            with patch.object(workflows, "OUTPUT_ROOT", Path(directory) / "outputs"), patch.object(
                workflows, "run_command", side_effect=commands.append
            ), patch.object(
                workflows,
                "publish_artifact",
                return_value={"status": "not_configured", "s3_uri": None, "url": None},
            ):
                workflows.create_lsdyna_animation(d3plot, max_frames=1, fps=12.5)

        self.assertTrue(commands[0][1].endswith("workflows/lsdyna/render_effective_plastic_strain.py"))
        self.assertEqual(commands[1][-1], "12.5")


if __name__ == "__main__":
    unittest.main()
