"""Run the catalogue for real and replay the consumers' pacts from the broker against it."""

import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn
from fastapi import FastAPI
from pact import Verifier
from pactlib import BROKER

from catalogue.store import ProductStore
from tests.provider.states import apply_state

PROVIDER = "catalogue"


class _Server(uvicorn.Server):
    def install_signal_handlers(self) -> None:  # only the main thread may do this
        pass


@contextmanager
def serving(app: FastAPI) -> Iterator[int]:
    """Serve the app on a free local port for the duration of the block."""
    with socket.socket() as probe:
        probe.bind(("localhost", 0))
        port = int(probe.getsockname()[1])
    server = _Server(uvicorn.Config(app, host="localhost", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline or not thread.is_alive():
            raise RuntimeError("The catalogue did not start")
        time.sleep(0.05)
    try:
        yield port
    finally:
        server.should_exit = True
        thread.join(timeout=10)


def verify_from_broker(
    app: FastAPI,
    store: ProductStore,
    *,
    version: str,
    branch: str,
    publish: bool,
) -> None:
    """Verify the pacts that matter for this provider version; raise if any interaction fails.

    Which pacts: the main branch of each consumer, the consumer branch with the same name as
    this branch, and whatever consumers have deployed or released. With `publish`, the result
    is sent to the broker so that `can-i-deploy` can use it.
    """

    def handle_state(state: str, **_: object) -> None:
        apply_state(store, state)

    with serving(app) as port:
        verifier = (
            Verifier(PROVIDER)
            .add_transport(url=f"http://localhost:{port}")
            .broker_source(BROKER, selector=True)
            .provider_branch(branch)
            .consumer_version(main_branch=True)
            .consumer_version(matching_branch=True)
            .consumer_version(deployed_or_released=True)
            .build()
            .state_handler(handle_state)
            .set_error_on_empty_pact()  # no pact found is a failure, not a pass
        )
        if publish:
            verifier.set_publish_options(version=version, branch=branch)
        verifier.verify()
