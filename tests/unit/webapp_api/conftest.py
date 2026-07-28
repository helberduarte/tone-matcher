from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from webapp_api.app import create_app


@pytest.fixture
def outputs_dir(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def client(outputs_dir: Path) -> TestClient:
    return TestClient(create_app(outputs_dir))
