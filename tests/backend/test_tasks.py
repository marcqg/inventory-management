"""
Tests for tasks API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_tasks():
    """Tasks live in a module-level list shared across tests, so empty it (in place,
    since main.py holds a reference to the same list) before and after each test."""
    mock_data.tasks.clear()
    yield
    mock_data.tasks.clear()


def _create(client, **overrides):
    payload = {"title": "Check stock", "priority": "high", "dueDate": "2025-10-08", **overrides}
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that no tasks are returned before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with a string id."""
        response = _create(client)
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], str)
        assert task["title"] == "Check stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"

    def test_create_task_ids_are_unique(self, client):
        """Test that ids stay unique even after a task is deleted."""
        first = _create(client).json()
        second = _create(client).json()
        client.delete(f"/api/tasks/{second['id']}")
        third = _create(client).json()

        assert len({first["id"], second["id"], third["id"]}) == 3

    def test_get_tasks_newest_first(self, client):
        """Test that the newest task is listed first (the client unshifts new tasks)."""
        _create(client, title="older")
        _create(client, title="newer")

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["newer", "older"]

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = _create(client, priority="urgent")
        assert response.status_code == 400

    def test_create_task_missing_title(self, client):
        """Test that a missing title fails validation."""
        response = client.post("/api/tasks", json={"priority": "low", "dueDate": "2025-10-08"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test that toggling flips between pending and completed."""
        task_id = _create(client).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task_id = _create(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/api-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/api-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_task_whitespace_title_rejected(self, client):
        """Test that a whitespace-only title is rejected rather than stored as empty."""
        response = _create(client, title="   ")
        assert response.status_code == 422
        assert client.get("/api/tasks").json() == []

    def test_create_task_title_is_stripped(self, client):
        """Test that surrounding whitespace is trimmed from the title."""
        assert _create(client, title="  Check stock  ").json()["title"] == "Check stock"

    def test_create_task_title_too_long(self, client):
        """Test that overly long titles are rejected."""
        assert _create(client, title="x" * 201).status_code == 422

    def test_create_task_invalid_due_date(self, client):
        """Test that a non-date dueDate is rejected."""
        assert _create(client, dueDate="not-a-date").status_code == 422
