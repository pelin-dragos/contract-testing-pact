"""Plant each change from `docs/breaking-changes.md` and check the whole chain reacts correctly.

For every change: verify the changed catalogue against the storefront pact, publish the result as
a catalogue version, and ask `can-i-deploy` whether that version may go to `test`.
"""

import re
from pathlib import Path
from typing import Any

import pytest
from pactlib import can_i_deploy, git_version

from catalogue.app import create_app
from catalogue.store import ProductStore
from tests.changes.conftest import ENVIRONMENT
from tests.changes.mutations import CHANGES, Change
from tests.provider.verification import verify_from_broker

ANSI = re.compile(r"\[[0-9;]*m")
CATALOGUE_DOC = Path(__file__).resolve().parents[2] / "docs" / "breaking-changes.md"


def _documented() -> dict[str, tuple[str, str]]:
    """Rows of the catalogue document: id -> (kind, expected outcome)."""
    rows = re.findall(
        r"^\| ([A-Z]\d{2}) \| ([a-z ]+) \|.*\| ([a-z ()]+) \|$",
        CATALOGUE_DOC.read_text("utf-8"),
        re.M,
    )
    return {row_id: (kind.strip(), expected.strip()) for row_id, kind, expected in rows}


def test_the_document_and_the_code_list_the_same_changes() -> None:
    documented = _documented()

    assert set(documented) == {change.id for change in CHANGES}
    for change in CHANGES:
        kind, expected = documented[change.id]
        assert kind == change.kind
        assert expected.startswith("accepted") == change.expected_accepted


def _verified(change: Change, version: str) -> bool:
    store = ProductStore()
    app = create_app(store)
    change.apply(app)
    try:
        verify_from_broker(app, store, version=version, branch=f"planted/{change.id}", publish=True)
    except RuntimeError:
        return False
    return True


@pytest.mark.broker
@pytest.mark.parametrize("change", CHANGES, ids=lambda change: change.id)
def test_change(
    change: Change,
    consumer_version: str,
    results: list[dict[str, Any]],
    capfd: pytest.CaptureFixture[str],
) -> None:
    version = f"{git_version()}.{change.id}"

    verified = _verified(change, version)
    output = ANSI.sub("", capfd.readouterr().out)
    gate = can_i_deploy("catalogue", version, ENVIRONMENT)

    results.append(
        {
            "id": change.id,
            "kind": change.kind,
            "title": change.title,
            "verified": verified,
            "gate_accepts": gate.returncode == 0,
            "what_failed": re.findall(r"^\s+(\$.*|has .* \(FAILED\)|.*\(FAILED\))$", output, re.M),
        }
    )
    assert verified == change.expected_accepted
    assert (gate.returncode == 0) == change.expected_accepted, gate.stdout
    if not change.expected_accepted:
        # A refusal must come with a named failure, not from the app breaking by accident.
        assert results[-1]["what_failed"]
