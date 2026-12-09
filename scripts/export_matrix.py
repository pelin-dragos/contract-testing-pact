"""Write the broker's compatibility matrix as one static HTML page (and the raw JSON).

The matrix is the artefact that shows the contracts: every consumer version against every
provider version, and whether the provider was verified.

Run: uv run python scripts/export_matrix.py [output-directory]   (default: reports/matrix)
"""

from __future__ import annotations

import html
import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx
from pactlib import BROKER, ROOT

STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:2rem;color:#1b1b1b;background:#fff}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid #767676;padding:.35rem .6rem;text-align:left;vertical-align:top}
th{background:#eef1f5}
.ok{font-weight:600;color:#0b5d1e}
.bad{font-weight:600;color:#9b1c1c}
code{font-size:13px}
"""


def fetch_matrix() -> dict[str, Any]:
    response = httpx.get(
        f"{BROKER}/matrix",
        params=[
            ("q[][pacticipant]", "storefront"),
            ("q[][pacticipant]", "catalogue"),
            ("latestby", "cvpv"),
            ("limit", "500"),
        ],
        timeout=15,
    )
    response.raise_for_status()
    return dict(response.json())


def _outcome(row: dict[str, Any]) -> tuple[str, str]:
    result = row.get("verificationResult")
    if result is None:
        return "not verified", "bad"
    return ("verified", "ok") if result["success"] else ("verification failed", "bad")


def _version_cell(version: dict[str, Any]) -> str:
    branch = html.escape(version.get("branch") or "")
    return f"<td><code>{html.escape(version['number'])}</code><br>{branch}</td>"


def render(matrix: dict[str, Any]) -> str:
    rows = []
    for row in matrix["matrix"]:
        label, css = _outcome(row)
        rows.append(
            "<tr>"
            f"{_version_cell(row['consumer']['version'])}"
            f"{_version_cell(row['provider']['version'])}"
            f'<td class="{css}">{label}</td>'
            "</tr>"
        )
    summary = matrix["summary"]
    return (
        "<!doctype html><html lang=en><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>Contract matrix</title><style>{STYLE}</style>"
        "<main><h1>Contract matrix</h1>"
        "<p>Each row is one <code>storefront</code> version (consumer) checked against one "
        "<code>catalogue</code> version (provider). Provider versions on a "
        "<code>planted/...</code> branch carry a deliberate change from "
        "<code>docs/breaking-changes.md</code>.</p>"
        f"<p>{summary['success']} verified, {summary['failed']} failed, "
        f"{summary['unknown']} not verified.</p>"
        "<table><thead><tr><th scope=col>Consumer version (storefront)</th>"
        "<th scope=col>Provider version (catalogue)</th><th scope=col>Result</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></main></html>"
    )


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "matrix"
    matrix = fetch_matrix()
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render(matrix), encoding="utf-8")
    (out / "matrix.json").write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
    summary = matrix["summary"]
    line = (
        f"Matrix: {summary['success']} verified, {summary['failed']} failed, "
        f"{summary['unknown']} not verified."
    )
    print(line)
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with Path(target).open("a", encoding="utf-8") as handle:
            handle.write(f"### Contract matrix\n{line}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
