"""Optional publication of final artifacts to Amazon S3."""

from __future__ import annotations

import os
from pathlib import Path


def publish_artifact(artifact: Path, key: str) -> dict[str, str | None]:
    """Upload an artifact when S3 is configured, otherwise retain it locally.

    Configure ``PARAVIEW_MCP_S3_BUCKET`` and standard AWS credentials to enable
    uploads. ``PARAVIEW_MCP_S3_PREFIX`` defaults to ``paraview-poc``.
    """
    bucket = os.environ.get("PARAVIEW_MCP_S3_BUCKET")
    if not bucket:
        return {"status": "not_configured", "s3_uri": None, "url": None}

    prefix = os.environ.get("PARAVIEW_MCP_S3_PREFIX", "paraview-poc").strip("/")
    object_key = "/".join(part for part in (prefix, key.lstrip("/")) if part)
    try:
        import boto3

        client = boto3.client("s3", region_name=os.environ.get("AWS_REGION"))
        client.upload_file(str(artifact), bucket, object_key)
        url = client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": object_key},
            ExpiresIn=int(os.environ.get("PARAVIEW_MCP_S3_URL_TTL_SECONDS", "3600")),
        )
    except Exception as error:  # pragma: no cover - provider errors vary by AWS setup
        raise RuntimeError(f"S3 upload failed for {artifact.name}: {error}") from error

    return {"status": "uploaded", "s3_uri": f"s3://{bucket}/{object_key}", "url": url}
