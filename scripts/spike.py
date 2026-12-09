"""Stage 1 spike: one consumer contract, one provider verification, one can-i-deploy gate.

Throwaway proof that the toolchain works end to end on this machine. Stage 2 replaces the
inline toy provider and consumer with the real services.

Run: uv run python scripts/spike.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import httpx
from pact import Pact, Verifier, match

ROOT = Path(__file__).resolve().parent.parent
PACTS = ROOT / "pacts"
BROKER = os.environ.get("BROKER_URL", f"http://127.0.0.1:{os.environ.get('BROKER_PORT', '19292')}")
CONSUMER = "storefront"
PROVIDER = "catalogue"

PRODUCT = {"id": 1, "sku": "HAMMER-1", "name": "Claw hammer", "price": 12.5, "currency": "EUR"}


def pact_cli(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run the Pact CLI that ships with `pact-python-cli`."""
    exe = shutil.which("pact", path=str(Path(sys.executable).parent))
    if exe is None:
        raise RuntimeError("pact CLI not found next to the Python interpreter")
    result = subprocess.run(
        [exe, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        cwd=ROOT,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"pact {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result


# --- consumer side -----------------------------------------------------------------------------


def get_product(base_url: str, product_id: int) -> dict[str, Any]:
    """The whole consumer: it reads only the fields it needs."""
    response = httpx.get(f"{base_url}/products/{product_id}", timeout=5)
    response.raise_for_status()
    body = response.json()
    return {k: body[k] for k in ("sku", "name", "price", "currency")}


def write_consumer_contract() -> None:
    pact = Pact(CONSUMER, PROVIDER).with_specification("V4")
    (
        pact.upon_receiving("a request for an existing product")
        .given("product 1 exists")
        .with_request("GET", "/products/1")
        .will_respond_with(200)
        .with_body(
            {
                "sku": match.str("HAMMER-1"),
                "name": match.str("Claw hammer"),
                "price": match.float(12.5),
                "currency": match.str("EUR"),
            },
            content_type="application/json",
        )
    )
    with pact.serve() as server:
        product = get_product(str(server.url).rstrip("/"), 1)
        assert product["sku"] == "HAMMER-1"
    pact.write_file(PACTS, overwrite=True)


# --- provider side -----------------------------------------------------------------------------


def make_provider(*, break_price: bool) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/products/1":
                body: dict[str, Any] = dict(PRODUCT)
                if break_price:
                    body["cost"] = body.pop("price")  # the planted breaking change
                status = 200
            else:
                body, status = {"error": "not found"}, 404
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            return

    return ThreadingHTTPServer(("localhost", 0), Handler)


def verify_provider(version: str, *, break_price: bool) -> bool:
    server = make_provider(break_price=break_price)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        verifier = (
            Verifier(PROVIDER)
            .add_transport(url=f"http://localhost:{port}")
            .broker_source(BROKER, selector=True)
            .consumer_version(main_branch=True)
            .build()
            .state_handler({"product 1 exists": lambda *_a, **_k: None}, teardown=False)
            .set_publish_options(version=version, branch="main")
        )
        try:
            verifier.verify()
        except Exception as error:
            print(f"  verification failed: {type(error).__name__}")
            return False
        return True
    finally:
        server.shutdown()
        server.server_close()


# --- the gate ----------------------------------------------------------------------------------


def can_i_deploy(pacticipant: str, version: str, environment: str) -> bool:
    result = pact_cli(
        "broker",
        "can-i-deploy",
        "--broker-base-url",
        BROKER,
        "--pacticipant",
        pacticipant,
        "--version",
        version,
        "--to-environment",
        environment,
        check=False,
    )
    print(f"  can-i-deploy {pacticipant} {version} -> {environment}: exit {result.returncode}")
    return result.returncode == 0


def record_deployment(pacticipant: str, version: str, environment: str) -> None:
    pact_cli(
        "broker",
        "record-deployment",
        "--broker-base-url",
        BROKER,
        "--pacticipant",
        pacticipant,
        "--version",
        version,
        "--environment",
        environment,
    )


def main() -> int:
    subprocess.run(["docker", "compose", "up", "-d", "--wait"], cwd=ROOT, check=True)

    print("1. consumer test writes the pact")
    write_consumer_contract()
    print(f"   {sorted(p.name for p in PACTS.glob('*.json'))}")

    print("2. publish the pact")
    pact_cli(
        "broker",
        "publish",
        str(PACTS),
        "--broker-base-url",
        BROKER,
        "--consumer-app-version",
        "c1",
        "--branch",
        "main",
    )

    print("3. provider v1 (compatible) verifies the pact")
    ok_v1 = verify_provider("p1", break_price=False)
    print(f"   verified: {ok_v1}")
    record_deployment(PROVIDER, "p1", "test")

    print("4. gate for the consumer")
    consumer_ok = can_i_deploy(CONSUMER, "c1", "test")
    record_deployment(CONSUMER, "c1", "test")

    print("5. provider v2 renames `price` to `cost` (breaking)")
    ok_v2 = verify_provider("p2", break_price=True)
    print(f"   verified: {ok_v2}")

    print("6. gate for both provider versions")
    gate_v1 = can_i_deploy(PROVIDER, "p1", "test")
    gate_v2 = can_i_deploy(PROVIDER, "p2", "test")

    expected = ok_v1 and consumer_ok and not ok_v2 and gate_v1 and not gate_v2
    print("SPIKE", "PASSED" if expected else "FAILED")
    return 0 if expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
