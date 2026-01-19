from __future__ import annotations

import logging
from datetime import datetime, timezone

import kopf


class ExampleCrdImplementation:
    def __init__(self) -> None:
        pass

    def create_update_operator_handler(self, spec, logger: logging.Logger, **_):
        logger.info(f" - {spec}")
        logger.info("hey handler")

    def timer_operator(self, uid, name, namespace, logger: logging.Logger, **_):
        logger.info(f" - {uid}, {name}, {namespace}")
        logger.info("hey timer")


co = ExampleCrdImplementation()


@kopf.on.login(id="client-setup", retries=3)
def login_fn(**kwargs):
    return kopf.login_via_client(**kwargs)


@kopf.on.startup()
def configure(settings: kopf.OperatorSettings, **_):
    settings.posting.reporting_component = "operator-v1"

    settings.batching.error_delays = [10, 20, 30]
    settings.networking.error_backoffs = [1 * 60, 2 * 60, 3 * 60]
    settings.networking.connect_timeout = 1 * 60
    settings.watching.server_timeout = 2 * 60
    settings.watching.client_timeout = 3 * 60


# curl http://localhost:8080/healthz
@kopf.on.probe(id="now")
def get_current_timestamp(**_):
    return datetime.now(timezone.utc).isoformat()


def suspend_operation(spec, **_):
    return not spec.get("suspend", False)


kopf.timer(
    "app.operator.ai/v1",
    "operatormanagers",
    interval=60,
    when=suspend_operation,
)(co.timer_operator)


kopf.on.create("app.operator.ai/v1", "operatormanagers", field="spec")(
    co.create_update_operator_handler
)

kopf.on.resume("app.operator.ai/v1", "operatormanagers", field="spec")(
    co.create_update_operator_handler
)
kopf.on.update("app.operator.ai/v1", "operatormanagers", field="spec")(
    co.create_update_operator_handler
)
