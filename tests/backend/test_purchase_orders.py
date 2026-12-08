"""
Tests for purchase order API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_purchase_orders():
    """Purchase orders live in a module-level list shared across tests, so empty it
    (in place, since main.py holds a reference to the same list) before and after each test."""
    mock_data.purchase_orders.clear()
    yield
    mock_data.purchase_orders.clear()


def _payload(backlog_item_id, **overrides):
    return {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-15",
        "notes": "Rush delivery",
        **overrides,
    }


def _first_backlog_id(client):
    return client.get("/api/backlog").json()[0]["id"]


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        backlog_id = _first_backlog_id(client)

        response = client.post("/api/purchase-orders", json=_payload(backlog_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_id
        assert po["supplier_name"] == "Acme Components"
        assert po["quantity"] == 350
        assert po["unit_cost"] == 12.5
        assert po["status"] == "Pending"
        assert po["notes"] == "Rush delivery"
        assert "-" in po["created_date"]

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching the purchase order attached to a backlog item."""
        backlog_id = _first_backlog_id(client)
        created = client.post("/api/purchase-orders", json=_payload(backlog_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_id}")
        assert response.status_code == 200
        assert response.json() == created

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a purchase order for a backlog item that has none."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "no purchase order" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test that a purchase order can't be created for an unknown backlog item."""
        response = client.post("/api/purchase-orders", json=_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_duplicate(self, client):
        """Test that a backlog item can only have one purchase order."""
        backlog_id = _first_backlog_id(client)
        client.post("/api/purchase-orders", json=_payload(backlog_id))

        response = client.post("/api/purchase-orders", json=_payload(backlog_id))
        assert response.status_code == 400
        assert "already has" in response.json()["detail"].lower()

    @pytest.mark.parametrize("overrides", [{"quantity": 0}, {"quantity": -5}, {"unit_cost": -1}])
    def test_create_purchase_order_invalid_numbers(self, client, overrides):
        """Test that non-positive quantity or negative unit cost is rejected."""
        response = client.post("/api/purchase-orders", json=_payload(_first_backlog_id(client), **overrides))
        assert response.status_code == 400

    def test_create_purchase_order_missing_fields(self, client):
        """Test that missing required fields fail validation."""
        response = client.post("/api/purchase-orders", json={"backlog_item_id": _first_backlog_id(client)})
        assert response.status_code == 422

    def test_backlog_reflects_purchase_order(self, client):
        """Test that /api/backlog exposes the new PO so the Dashboard shows 'View PO'."""
        backlog_id = _first_backlog_id(client)
        before = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert before["has_purchase_order"] is False
        assert before["purchase_order_id"] is None

        po = client.post("/api/purchase-orders", json=_payload(backlog_id)).json()

        after = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert after["has_purchase_order"] is True
        assert after["purchase_order_id"] == po["id"]

    def test_create_purchase_order_rejects_infinite_unit_cost(self, client):
        """Test that Infinity (accepted by Python's JSON parser) is rejected, not stored as null."""
        body = '{"backlog_item_id":"1","supplier_name":"x","quantity":1,"unit_cost":Infinity,"expected_delivery_date":"2025-11-15"}'
        response = client.post("/api/purchase-orders", content=body, headers={"content-type": "application/json"})
        assert response.status_code == 422
        assert client.get("/api/purchase-orders/1").status_code == 404

    def test_create_purchase_order_invalid_date(self, client):
        """Test that a non-date delivery date is rejected."""
        response = client.post(
            "/api/purchase-orders", json=_payload(_first_backlog_id(client), expected_delivery_date="soon")
        )
        assert response.status_code == 422

    def test_create_purchase_order_oversized_fields(self, client):
        """Test that over-long supplier names and notes are rejected."""
        backlog_id = _first_backlog_id(client)
        assert client.post("/api/purchase-orders", json=_payload(backlog_id, supplier_name="s" * 201)).status_code == 422
        assert client.post("/api/purchase-orders", json=_payload(backlog_id, notes="n" * 2001)).status_code == 422

    def test_create_purchase_order_date_stored_as_iso_string(self, client):
        """Test that the validated date round-trips as an ISO string."""
        po = client.post("/api/purchase-orders", json=_payload(_first_backlog_id(client))).json()
        assert po["expected_delivery_date"] == "2025-11-15"
