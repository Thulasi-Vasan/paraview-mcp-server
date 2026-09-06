"""Versioned, machine-readable MCP response contracts."""

import pytest
from pydantic import ValidationError


def test_inspection_contract_uses_stable_action_ids():
    """The agent must route from identifiers rather than display text."""
    from paraview_mcp_server.contracts import FieldInfo, InspectionResponse

    response = InspectionResponse(
        status="supported",
        input_id="input-1",
        display_name="d3plot",
        solver="ls-dyna",
        result_kind="lsdyna-d3plot",
        result_set=["d3plot", "d3plot01"],
        fields=[
            FieldInfo(
                id="effective-plastic-strain",
                label="Effective plastic strain",
                association="cell",
            )
        ],
        timestep_count=16,
        supported_actions=["create-result-preview", "create-contour-animation"],
        validation_notes=["Technical-feasibility output only."],
    )

    assert response.schema_version == "1.0"
    assert response.supported_actions == ["create-result-preview", "create-contour-animation"]


def test_action_result_requires_artifact_media_type():
    """Artifacts must be safe for the UI to render without guessing a type."""
    from paraview_mcp_server.contracts import ActionResult

    with pytest.raises(ValidationError):
        ActionResult.model_validate(
            {
                "schema_version": "1.0",
                "run_id": "run-1",
                "status": "complete",
                "artifacts": [{"id": "artifact-1"}],
            }
        )


def test_contract_models_forbid_unknown_fields():
    """Unexpected server fields require an intentional versioned change."""
    from paraview_mcp_server.contracts import Publication

    with pytest.raises(ValidationError):
        Publication.model_validate({"status": "not-configured", "unexpected": True})


def test_model_dict_serializes_contract_models_for_mcp_responses():
    """The MCP layer receives standard JSON-safe dictionaries, not Pydantic objects."""
    from paraview_mcp_server.contracts import Publication, model_dict

    assert model_dict(Publication(status="uploaded", s3_uri="s3://private/result.png")) == {
        "status": "uploaded",
        "s3_uri": "s3://private/result.png",
        "url": None,
    }
