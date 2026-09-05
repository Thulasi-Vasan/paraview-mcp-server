"""Public MCP-tool contract for the ParaView post-processing server."""

import asyncio
import unittest


class McpToolContractTest(unittest.TestCase):
    def test_server_exposes_the_three_supported_postprocessing_tools(self):
        """Removing or renaming an agreed MCP capability must break this contract."""
        from paraview_mcp_server.server import mcp

        tools = asyncio.run(mcp.list_tools())

        self.assertEqual(
            {tool.name for tool in tools},
            {
                "inspect_solver_result",
                "create_strain_animation",
                "create_force_stroke_and_energy_plots",
            },
        )


if __name__ == "__main__":
    unittest.main()
