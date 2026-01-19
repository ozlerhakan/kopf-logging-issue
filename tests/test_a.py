import os.path
import subprocess
import time

import kopf.testing
import pytest

SUBPROCESS_TIMEOUT = 220

manager_crd_yaml = os.path.relpath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "crd.yaml",
    )
)
obj_yaml_01 = os.path.relpath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "samples.yaml",
    )
)
operator_py = os.path.relpath(os.path.join(os.path.dirname(__file__), "..", "main.py"))


@pytest.fixture(autouse=True)
def obj_absent():
    yield

    subprocess.run(
        [
            "kubectl",
            "patch",
            "-f",
            obj_yaml_01,
            "-p",
            '{"metadata":{"finalizers":[]}}',
            "--type",
            "merge",
        ],
        check=False,
        timeout=SUBPROCESS_TIMEOUT,
        capture_output=True,
    )
    subprocess.run(
        f"kubectl delete -f {obj_yaml_01}",
        check=False,
        timeout=SUBPROCESS_TIMEOUT,
        capture_output=True,
        shell=True,
    )
    subprocess.run(
        f"kubectl delete -f {manager_crd_yaml}",
        check=False,
        timeout=SUBPROCESS_TIMEOUT,
        capture_output=True,
        shell=True,
    )


def test_operator_logging():
    settings = kopf.OperatorSettings()
    settings.watching.server_timeout = 10

    with kopf.testing.KopfRunner(
        ["run", "--all-namespaces", operator_py],
        timeout=300,
        settings=settings,
    ) as runner:
        subprocess.run(
            f"kubectl apply -f {obj_yaml_01}",
            shell=True,
            check=True,
            timeout=SUBPROCESS_TIMEOUT,
            capture_output=True,
        )
        time.sleep(100)

    assert runner.exception is None
    assert runner.exit_code == 0
