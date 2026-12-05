"""Strict JSON codec for immutable worker-authored result publications."""
from __future__ import annotations

import hashlib
import json
from typing import Any

from ..domain import (
    WorkerChildProposal,
    WorkerResultKind,
    WorkerResultPublication,
    WorkerResultKernel,
)


class WorkerResultJsonError(ValueError):
    """Raised when worker-authored result JSON violates the frozen contract."""


_TOP_LEVEL_KEYS = {
    "publication_id",
    "action_id",
    "action_generation",
    "process_id",
    "process_generation",
    "executor_id",
    "worker_slot_id",
    "session_generation",
    "packet_sha256",
    "kind",
    "observed_at",
    "result_payload_ref",
    "result_payload_sha256",
    "result_payload",
    "evidence_refs",
    "reason",
    "wait_key",
    "children",
}
_CHILD_KEYS = {
    "process_id",
    "objective",
    "dependencies",
    "mandatory_constraints",
    "provenance_refs",
    "authority_refs",
    "validator_contracts",
    "output_schema_refs",
}


def _string_tuple(
    value: object,
    *,
    field: str,
) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise WorkerResultJsonError(f"{field}_must_be_array")
    if any(not isinstance(item, str) or not item for item in value):
        raise WorkerResultJsonError(f"{field}_must_contain_strings")
    return tuple(value)


def _optional_string(
    payload: dict[str, Any],
    name: str,
) -> str | None:
    value = payload.get(name)
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise WorkerResultJsonError(f"{name}_invalid")
    return value


def _inline_result_payload(
    payload: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    value = payload.get("result_payload")
    if value is None:
        return None, None
    if not isinstance(value, dict):
        raise WorkerResultJsonError(
            "worker_result_inline_payload_object_required"
        )
    try:
        canonical = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WorkerResultJsonError(
            "worker_result_inline_payload_invalid"
        ) from exc
    if len(canonical) > 65_536:
        raise WorkerResultJsonError(
            "worker_result_inline_payload_too_large"
        )
    return value, hashlib.sha256(canonical).hexdigest()


def extract_inline_result_payload_json(
    raw: bytes,
) -> tuple[dict[str, Any] | None, str | None]:
    """Return an immutable candidate's optional inline RESULT payload and hash."""

    if not raw:
        raise WorkerResultJsonError("worker_result_json_empty")
    if len(raw) > 1_048_576:
        raise WorkerResultJsonError("worker_result_json_too_large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise WorkerResultJsonError("worker_result_json_invalid") from exc
    if not isinstance(payload, dict):
        raise WorkerResultJsonError("worker_result_json_object_required")
    return _inline_result_payload(payload)


def parse_worker_result_json(
    raw: bytes,
    *,
    source_ref: str,
) -> WorkerResultPublication:
    """Parse exact immutable bytes and bind their SHA-256 into the publication."""

    if not raw:
        raise WorkerResultJsonError("worker_result_json_empty")
    if len(raw) > 1_048_576:
        raise WorkerResultJsonError("worker_result_json_too_large")
    if not source_ref:
        raise WorkerResultJsonError("worker_result_source_ref_required")

    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise WorkerResultJsonError("worker_result_json_invalid") from exc
    if not isinstance(payload, dict):
        raise WorkerResultJsonError("worker_result_json_object_required")
    unknown = set(payload) - _TOP_LEVEL_KEYS
    if unknown:
        raise WorkerResultJsonError(
            "worker_result_unknown_fields:" + ",".join(sorted(unknown))
        )

    inline_payload, inline_payload_sha256 = _inline_result_payload(
        payload
    )

    children_raw = payload.get("children", [])
    if not isinstance(children_raw, list):
        raise WorkerResultJsonError("children_must_be_array")
    children: list[WorkerChildProposal] = []
    for raw_child in children_raw:
        if not isinstance(raw_child, dict):
            raise WorkerResultJsonError("child_must_be_object")
        child_unknown = set(raw_child) - _CHILD_KEYS
        if child_unknown:
            raise WorkerResultJsonError(
                "worker_result_child_unknown_fields:"
                + ",".join(sorted(child_unknown))
            )
        process_id = raw_child.get("process_id")
        objective = raw_child.get("objective")
        if (
            not isinstance(process_id, str)
            or not process_id
            or not isinstance(objective, str)
            or not objective
        ):
            raise WorkerResultJsonError(
                "worker_result_child_identity_required"
            )
        children.append(
            WorkerChildProposal(
                process_id=process_id,
                objective=objective,
                dependencies=_string_tuple(
                    raw_child.get("dependencies"),
                    field="child_dependencies",
                ),
                mandatory_constraints=_string_tuple(
                    raw_child.get("mandatory_constraints"),
                    field="child_mandatory_constraints",
                ),
                provenance_refs=_string_tuple(
                    raw_child.get("provenance_refs"),
                    field="child_provenance_refs",
                ),
                authority_refs=_string_tuple(
                    raw_child.get("authority_refs"),
                    field="child_authority_refs",
                ),
                validator_contracts=_string_tuple(
                    raw_child.get("validator_contracts"),
                    field="child_validator_contracts",
                ),
                output_schema_refs=_string_tuple(
                    raw_child.get("output_schema_refs"),
                    field="child_output_schema_refs",
                ),
            )
        )

    raw_kind = payload.get("kind")
    if not isinstance(raw_kind, str) or not raw_kind:
        raise WorkerResultJsonError("worker_result_kind_required")
    try:
        kind = WorkerResultKind(raw_kind)
    except ValueError as exc:
        raise WorkerResultJsonError(
            f"worker_result_kind_unknown:{raw_kind}"
        ) from exc

    derived_payload_ref = None
    derived_payload_sha256 = None
    if inline_payload is not None:
        if kind != WorkerResultKind.RESULT:
            raise WorkerResultJsonError(
                "worker_result_inline_payload_requires_result"
            )
        publication_id = payload.get("publication_id")
        if not isinstance(publication_id, str) or not publication_id:
            raise WorkerResultJsonError(
                "worker_result_inline_payload_publication_id_required"
            )
        derived_payload_ref = (
            f"inline-worker-result://{publication_id}"
        )
        derived_payload_sha256 = inline_payload_sha256
        supplied_ref = payload.get("result_payload_ref")
        if (
            supplied_ref is not None
            and supplied_ref != derived_payload_ref
        ):
            raise WorkerResultJsonError(
                "worker_result_inline_payload_ref_mismatch"
            )
        supplied_sha256 = payload.get("result_payload_sha256")
        if (
            supplied_sha256 is not None
            and supplied_sha256 != derived_payload_sha256
        ):
            raise WorkerResultJsonError(
                "worker_result_inline_payload_sha256_mismatch"
            )

    try:
        publication = WorkerResultPublication(
            publication_id=str(payload["publication_id"]),
            source_ref=source_ref,
            source_sha256=hashlib.sha256(raw).hexdigest(),
            action_id=str(payload["action_id"]),
            action_generation=int(payload["action_generation"]),
            process_id=str(payload["process_id"]),
            process_generation=int(payload["process_generation"]),
            executor_id=str(payload["executor_id"]),
            worker_slot_id=str(payload["worker_slot_id"]),
            session_generation=int(payload["session_generation"]),
            packet_sha256=str(payload["packet_sha256"]),
            kind=kind,
            observed_at=str(payload["observed_at"]),
            result_payload_ref=(
                derived_payload_ref
                if inline_payload is not None
                else _optional_string(payload, "result_payload_ref")
            ),
            result_payload_sha256=(
                derived_payload_sha256
                if inline_payload is not None
                else _optional_string(payload, "result_payload_sha256")
            ),
            evidence_refs=_string_tuple(
                payload.get("evidence_refs"),
                field="evidence_refs",
            ),
            reason=_optional_string(payload, "reason"),
            wait_key=_optional_string(payload, "wait_key"),
            children=tuple(children),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise WorkerResultJsonError(
            "worker_result_required_field_invalid"
        ) from exc

    try:
        WorkerResultKernel.validate_publication(publication)
    except RuntimeError as exc:
        raise WorkerResultJsonError(str(exc)) from exc
    return publication
