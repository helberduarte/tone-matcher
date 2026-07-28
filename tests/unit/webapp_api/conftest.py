from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from webapp_api.app import create_app


@pytest.fixture
def outputs_dir(tmp_path: Path) -> Path:
    return tmp_path / "outputs"


@pytest.fixture
def base_dir(tmp_path: Path) -> Path:
    return tmp_path / "inputs"


@pytest.fixture
def client(outputs_dir: Path, base_dir: Path) -> TestClient:
    return TestClient(create_app(outputs_dir, base_dir=base_dir))
