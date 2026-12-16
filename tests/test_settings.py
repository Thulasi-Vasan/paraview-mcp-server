"""Configuration behavior for local-only MCP workflow paths."""

from pathlib import Path


def test_settings_reads_resolved_input_output_and_pvbatch_paths(monkeypatch, tmp_path):
    """All externally configurable paths become absolute before workflows use them."""
    from paraview_mcp_server.settings import McpSettings

    input_root = tmp_path / "inputs"
    output_root = tmp_path / "outputs"
    pvbatch = tmp_path / "bin" / "pvbatch"
    monkeypatch.setenv("PARAVIEW_MCP_INPUT_ROOT", str(input_root))
    monkeypatch.setenv("PARAVIEW_MCP_OUTPUT_ROOT", str(output_root))
    monkeypatch.setenv("PARAVIEW_MCP_PVBATCH", str(pvbatch))

    settings = McpSettings.from_environment()

    assert settings.input_root == input_root.resolve()
    assert settings.output_root == output_root.resolve()
    assert settings.pvbatch == pvbatch.resolve()
