"""Local-only behavior for optional artifact publication."""

import os
import sys
from types import SimpleNamespace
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

    def test_publish_returns_private_s3_reference_when_configured(self):
        """Configured publication must return the bucket key and a presigned URL."""
        from paraview_mcp_server.storage import publish_artifact

        class FakeS3Client:
            def upload_file(self, filename, bucket, key):
                del filename, bucket, key

            def generate_presigned_url(self, operation, Params, ExpiresIn):
                del operation, Params, ExpiresIn
                return "https://private.example.test/artifact"

        fake_boto3 = SimpleNamespace(client=lambda service, region_name: FakeS3Client())
        environment = {
            "PARAVIEW_MCP_S3_BUCKET": "tachyon-private-artifacts",
            "PARAVIEW_MCP_S3_PREFIX": "paraview-artifacts",
            "PARAVIEW_MCP_S3_URL_TTL_SECONDS": "3600",
            "AWS_REGION": "ap-south-1",
        }
        with TemporaryDirectory() as directory, patch.dict(os.environ, environment, clear=True), patch.dict(
            sys.modules, {"boto3": fake_boto3}
        ):
            result = publish_artifact(Path(directory) / "plot.png", "lsdyna/plot.png")

        self.assertEqual(
            result,
            {
                "status": "uploaded",
                "s3_uri": "s3://tachyon-private-artifacts/paraview-artifacts/lsdyna/plot.png",
                "url": "https://private.example.test/artifact",
            },
        )


if __name__ == "__main__":
    unittest.main()
