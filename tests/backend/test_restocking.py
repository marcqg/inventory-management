"""
Tests for restocking API endpoints (demand-based restock orders).
"""
from datetime import date, timedelta

import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_submitted_orders():
    """Submitted orders live in a module-level list shared across tests, so empty it
    (in place, since main.py holds a reference to the same list) before and after each test."""
    mock_data.submitted_orders.clear()
    yield
    mock_data.submitted_orders.clear()


def _forecast(client, sku):
    """Look up a demand forecast record by SKU."""
    return next(f for f in client.get("/api/demand").json() if f["item_sku"] == sku)


class TestDemandRestockFields:
    """The demand forecast carries the data restocking needs."""

    def test_demand_includes_restock_fields(self, client):
        """Test that every forecast has cost, stock and lead time."""
        data = client.get("/api/demand").json()
        assert len(data) > 0

        for item in data:
            assert isinstance(item["unit_cost"], (int, float))
            assert item["unit_cost"] > 0
            assert isinstance(item["quantity_on_hand"], int)
            assert item["quantity_on_hand"] >= 0
            assert isinstance(item["lead_time_days"], int)
            assert item["lead_time_days"] > 0


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_get_submitted_orders_empty(self, client):
        """Test that no orders are returned before anything is submitted."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test submitting a valid order."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 5000, "items": [{"item_sku": "WDG-001", "quantity": 100}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["budget"] == 5000
        assert len(order["items"]) == 1
        assert order["items"][0]["item_sku"] == "WDG-001"
        assert order["items"][0]["quantity"] == 100

    def test_order_costs_come_from_server_data(self, client):
        """Test that unit cost and totals are computed from demand data, not the client."""
        forecast = _forecast(client, "WDG-001")
        response = client.post(
            "/api/restocking/orders",
            # An extra client-supplied price must be ignored
            json={"budget": 5000, "items": [{"item_sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}]},
        )
        assert response.status_code == 201

        order = response.json()
        assert order["items"][0]["unit_cost"] == forecast["unit_cost"]
        expected = round(10 * forecast["unit_cost"], 2)
        assert abs(order["items"][0]["line_total"] - expected) < 0.01
        assert abs(order["total_cost"] - expected) < 0.01

    def test_lead_time_is_longest_item_lead_time(self, client):
        """Test that the order lead time is the max across its items."""
        wdg = _forecast(client, "WDG-001")
        flt = _forecast(client, "FLT-405")
        response = client.post(
            "/api/restocking/orders",
            json={
                "budget": 100000,
                "items": [
                    {"item_sku": "WDG-001", "quantity": 5},
                    {"item_sku": "FLT-405", "quantity": 5},
                ],
            },
        )
        assert response.status_code == 201

        order = response.json()
        expected_days = max(wdg["lead_time_days"], flt["lead_time_days"])
        assert order["lead_time_days"] == expected_days
        expected_date = (date.today() + timedelta(days=expected_days)).isoformat()
        assert order["expected_delivery"] == expected_date

    def test_submitted_order_appears_in_list_newest_first(self, client):
        """Test that submitted orders are listed, newest first."""
        for sku in ["WDG-001", "FLT-405"]:
            response = client.post(
                "/api/restocking/orders",
                json={"budget": 100000, "items": [{"item_sku": sku, "quantity": 1}]},
            )
            assert response.status_code == 201

        orders = client.get("/api/restocking/orders").json()
        assert len(orders) == 2
        assert orders[0]["items"][0]["item_sku"] == "FLT-405"
        assert orders[1]["items"][0]["item_sku"] == "WDG-001"
        assert orders[0]["order_number"] != orders[1]["order_number"]

    def test_submitted_orders_do_not_affect_existing_orders(self, client):
        """Test that restock orders stay out of the customer orders list and dashboard."""
        orders_before = client.get("/api/orders").json()
        summary_before = client.get("/api/dashboard/summary").json()

        client.post(
            "/api/restocking/orders",
            json={"budget": 100000, "items": [{"item_sku": "WDG-001", "quantity": 10}]},
        )

        assert client.get("/api/orders").json() == orders_before
        assert client.get("/api/dashboard/summary").json() == summary_before

    def test_order_over_budget_rejected(self, client):
        """Test that an order costing more than the budget is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1, "items": [{"item_sku": "WDG-001", "quantity": 100}]},
        )
        assert response.status_code == 422
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_order_exactly_at_budget_accepted(self, client):
        """Test that a total equal to the budget is allowed."""
        forecast = _forecast(client, "FLT-405")
        budget = round(10 * forecast["unit_cost"], 2)
        response = client.post(
            "/api/restocking/orders",
            json={"budget": budget, "items": [{"item_sku": "FLT-405", "quantity": 10}]},
        )
        assert response.status_code == 201

    def test_empty_order_rejected(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU returns 404."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 404
        assert "NOPE-999" in response.json()["detail"]

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        """Test that zero or negative quantities fail validation."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": quantity}]},
        )
        assert response.status_code == 422

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget fails validation."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": -10, "items": [{"item_sku": "WDG-001", "quantity": 1}]},
        )
        assert response.status_code == 422

    def test_missing_fields_rejected(self, client):
        """Test that a malformed body fails validation."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 422


class TestRestockingInputLimits:
    """Input hardening on POST /api/restocking/orders."""

    def test_infinite_budget_rejected(self, client):
        """Test that an Infinity budget (valid for Python's JSON parser) is rejected."""
        sku = client.get("/api/demand").json()[0]["item_sku"]
        body = '{"budget": Infinity, "items": [{"item_sku": "%s", "quantity": 1}]}' % sku
        response = client.post("/api/restocking/orders", content=body, headers={"content-type": "application/json"})
        assert response.status_code == 422
        assert client.get("/api/restocking/orders").json() == []

    def test_too_many_lines_rejected(self, client):
        """Test that the number of order lines is capped."""
        sku = client.get("/api/demand").json()[0]["item_sku"]
        items = [{"item_sku": sku, "quantity": 1}] * 501
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": items})
        assert response.status_code == 422
