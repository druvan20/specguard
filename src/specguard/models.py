"""Core data models and exception hierarchy for SpecGuard."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class SpecGuardError(Exception):
    """Base exception for expected SpecGuard operational failures."""


class ConfigError(SpecGuardError):
    """Raised when SpecGuard configuration is missing, invalid, or malformed."""


class ExtractionError(SpecGuardError):
    """Raised when extracting or validating an OpenAPI specification fails."""


class SnapshotError(SpecGuardError):
    """Raised when saving, loading, or validating a baseline snapshot fails."""


class NormalizationError(SpecGuardError):
    """Raised when normalizing an OpenAPI specification fails."""


class Compatibility(StrEnum):
    """Independent API change classifications (not a linear severity hierarchy)."""

    BREAKING = "breaking"
    COMPATIBLE = "compatible"
    INFORMATIONAL = "informational"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class SpecDocument:
    """Validated OpenAPI specification document and its source metadata."""

    spec: dict[str, Any]
    openapi_version: str
    source: str


@dataclass(frozen=True)
class RuleInfo:
    """Metadata describing a compatibility rule and its classification assumption."""

    id: str
    title: str
    default_classification: Compatibility
    description: str
    assumption: str


@dataclass(frozen=True)
class Finding:
    """A single compatibility finding emitted by a rule."""

    rule_id: str
    classification: Compatibility
    location: str
    message: str
    assumption: str
    before: Any = None
    after: Any = None
    context: str = ""


@dataclass(frozen=True)
class CheckSummary:
    """Aggregate summary of classified findings and pass/fail evaluation."""

    counts: dict[str, int]
    passed: bool
    fail_on: frozenset[Compatibility]


@dataclass(frozen=True)
class CheckResult:
    """Complete result of comparing a current OpenAPI spec against a baseline."""

    schema_version: str
    baseline_source: str
    current_source: str
    findings: tuple[Finding, ...]
    summary: CheckSummary
