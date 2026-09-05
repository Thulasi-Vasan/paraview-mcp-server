"""Local-only behavior for optional artifact publication."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


class ArtifactPublicationTest(unittest.TestCase):
    def test_publish_returns_not_configured_without_bucket(self):
        """Missing S3 configuration must retain artifacts locally and never contact AWS."""
        from paraview_mcp_server.storage import publish_artifact

        with TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            result = publish_artifact(Path(directory) / "plot.png", "lsdyna/plot.png")

        self.assertEqual(result, {"status": "not_configured", "s3_uri": None, "url": None})


if __name__ == "__main__":
    unittest.main()
