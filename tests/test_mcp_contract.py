"""Public MCP-tool contract for the ParaView post-processing server."""

import asyncio
import unittest
from unittest.mock import patch


class McpToolContractTest(unittest.TestCase):
    def test_server_exposes_the_supported_postprocessing_tools(self):
        """Removing or renaming an agreed MCP capability must break this contract."""
        from paraview_mcp_server.server import mcp

        tools = asyncio.run(mcp.list_tools())

        self.assertEqual(
            {tool.name for tool in tools},
            {
                "inspect_solver_result",
                "create_strain_animation",
                "create_force_stroke_and_energy_plots",
                "create_result_preview",
                "create_contour_animation",
                "create_energy_balance_plot",
                "create_force_stroke_plot",
                "export_time_history",
            },
        )

    def test_preview_tool_delegates_to_the_mcp_workflow(self):
        """The public tool must not recurse into its own decorated wrapper."""
        from paraview_mcp_server import server

        expected = {"status": "complete"}
        with patch.object(server, "create_preview_workflow", return_value=expected) as workflow:
            result = server.create_result_preview("/tmp/result.erfh5")

        self.assertEqual(result, expected)
        workflow.assert_called_once()


if __name__ == "__main__":
    unittest.main()
