import pytest
from fastapi.testclient import TestClient

from backend.main import app


# Reusable FastAPI test client for endpoint tests
@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
