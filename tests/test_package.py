"""Minimal package smoke test for SpecGuard."""

import specguard


def test_package_version() -> None:
    """Verify SpecGuard imports and exposes the expected initial version."""
    assert specguard.__version__ == "0.2.0"
