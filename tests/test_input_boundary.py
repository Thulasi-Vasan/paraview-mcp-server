"""MCP input-root containment checks."""

from pathlib import Path

import pytest


def test_validate_input_accepts_file_inside_root(tmp_path):
    """A regular solver file in the configured root is allowed."""
    from paraview_mcp_server.settings import validate_input_file

    root = tmp_path / "inputs"
    root.mkdir()
    result = root / "result.erfh5"
    result.touch()

    assert validate_input_file(result, root) == result.resolve()


def test_validate_input_rejects_file_outside_root(tmp_path):
    """A caller cannot point a workflow at arbitrary local files."""
    from paraview_mcp_server.settings import validate_input_file

    root = tmp_path / "inputs"
    root.mkdir()
    outside = tmp_path / "outside.erfh5"
    outside.touch()

    with pytest.raises(ValueError, match="outside configured input root"):
        validate_input_file(outside, root)


def test_validate_input_rejects_symlink_escape(tmp_path):
    """Resolving a link must not bypass the root containment policy."""
    from paraview_mcp_server.settings import validate_input_file

    root = tmp_path / "inputs"
    root.mkdir()
    outside = tmp_path / "outside.erfh5"
    outside.touch()
    link = root / "linked.erfh5"
    link.symlink_to(outside)

    with pytest.raises(ValueError, match="outside configured input root"):
        validate_input_file(link, root)
