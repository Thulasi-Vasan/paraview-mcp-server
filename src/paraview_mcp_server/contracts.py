"""Versioned, machine-readable MCP response models."""

from __future__ import annotations

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict


SCHEMA_VERSION: Final = "1.0"

SolverId = Literal["ls-dyna", "erfh5"]
ResultKind = Literal["lsdyna-d3plot", "lsdyna-binout", "erfh5"]
ActionId = Literal[
    "create-result-preview",
    "create-contour-animation",
    "create-energy-balance-plot",
    "create-force-stroke-plot",
    "export-time-history",
]
MediaType = Literal["image/png", "image/gif", "text/csv"]


class ContractModel(BaseModel):
    """Base model that rejects fields absent from this contract version."""

    model_config = ConfigDict(extra="forbid")


class FieldInfo(ContractModel):
    """A renderable or exportable result field discovered during inspection."""

    id: str
    label: str
    association: Literal["point", "cell", "field", "unknown"]


class Publication(ContractModel):
    """Optional private S3 publication information for a local artifact."""

    status: Literal["not-configured", "uploaded", "failed"]
    s3_uri: str | None = None
    url: str | None = None


class Artifact(ContractModel):
    """One local artifact that may also have a private publication."""

    id: str
    label: str
    media_type: MediaType
    local_path: str
    publication: Publication


class ErrorDetail(ContractModel):
    """A safe, stable failure description for the local agent and UI."""

    code: str
    message: str
    retryable: bool
    diagnostic_path: str | None = None


class InspectionResponse(ContractModel):
    """Normalized solver-result metadata that drives allowed UI actions."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    status: Literal["supported", "not-supported"]
    input_id: str
    display_name: str
    solver: SolverId | None = None
    result_kind: ResultKind | None = None
    result_set: list[str] = []
    fields: list[FieldInfo] = []
    timestep_count: int | None = None
    supported_actions: list[ActionId] = []
    history_series: list[str] = []
    validation_notes: list[str] = []
    error: ErrorDetail | None = None


class ActionResult(ContractModel):
    """Normalized response from an artifact-producing MCP action."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    run_id: str
    status: Literal["complete", "failed"]
    input_id: str | None = None
    action_id: ActionId | None = None
    effective_parameters: dict[str, object] = {}
    artifacts: list[Artifact]
    metadata: dict[str, object] = {}
    validation_notes: list[str] = []
    error: ErrorDetail | None = None


def model_dict(model: BaseModel) -> dict[str, object]:
    """Return a JSON-safe dictionary for an MCP tool response."""
    return model.model_dump(mode="json")
