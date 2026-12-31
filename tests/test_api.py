"""Tests for the FastAPI REST interface."""

import pytest
from fastapi.testclient import TestClient

from text_to_sql.api import app, get_pipeline
from text_to_sql.schemas import QueryResponse


class FakePipeline:
    """Pipeline substitute that avoids external service calls."""

    def run(self, question: str, database_schema: str) -> QueryResponse:
        return QueryResponse(
            status="validated",
            sql_query="SELECT name FROM users",
            explanation="Returns user names.",
            tables_used=["users"],
            conditions_applied=[],
        )


@pytest.fixture
def client():
    app.dependency_overrides[get_pipeline] = lambda: FakePipeline()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["documentation"] == "/docs"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_query_endpoint(client):
    response = client.post(
        "/api/v1/query",
        json={
            "question": "Show all user names",
            "database_schema": "users(id INTEGER, name TEXT)",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validated"
    assert response.json()["sql_query"] == "SELECT name FROM users"


def test_query_endpoint_rejects_empty_question(client):
    response = client.post(
        "/api/v1/query",
        json={
            "question": "",
            "database_schema": "users(id INTEGER, name TEXT)",
        },
    )

    assert response.status_code == 422


def test_query_endpoint_requires_schema(client):
    response = client.post(
        "/api/v1/query",
        json={"question": "Show all users"},
    )

    assert response.status_code == 422
