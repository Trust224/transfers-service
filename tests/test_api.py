import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app

client = TestClient(app)


def new_transfer(amount=100, customer=1, recipient=1):
    return client.post(
        "/transfers",
        json={"customerId": customer, "recipientId": recipient, "amount": amount},
    )


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_fails_when_db_down(monkeypatch):
    def broken():
        raise RuntimeError("db down")

    monkeypatch.setattr(main, "get_conn", broken)
    assert client.get("/health").status_code == 503


def test_create_transfer_success():
    r = new_transfer(100)
    assert r.status_code == 201
    body = r.json()
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["status"] == "PENDING"


def test_create_transfer_minimum_fee():
    r = new_transfer(10)
    assert r.status_code == 201
    assert r.json()["fee"] == "2.00"
    assert r.json()["total"] == "12.00"


@pytest.mark.parametrize("amount", [9.99, 5, 1000.01, 0, -50])
def test_create_transfer_amount_out_of_range(amount):
    r = new_transfer(amount)
    assert r.status_code == 400
    assert "amount" in r.json()["detail"]


def test_create_transfer_missing_field():
    r = client.post("/transfers", json={"customerId": 1, "amount": 50})
    assert r.status_code == 400
    assert "recipientId" in r.json()["detail"]


def test_create_transfer_not_a_number():
    assert new_transfer("abc").status_code == 400


def test_create_transfer_unknown_customer():
    assert new_transfer(50, customer=9999).status_code == 400


def test_create_transfer_recipient_of_another_customer():
    r = new_transfer(50, customer=1, recipient=3)  # recipient 3 belongs to customer 2
    assert r.status_code == 400
    assert "does not belong" in r.json()["detail"]


def test_get_transfer_and_404():
    created = new_transfer(75).json()
    r = client.get(f"/transfers/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]
    assert client.get("/transfers/999999").status_code == 404


def test_cancel_pending_then_conflict():
    created = new_transfer(60).json()
    r = client.patch(f"/transfers/{created['id']}/cancel")
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELLED"
    # second cancel: no longer PENDING
    assert client.patch(f"/transfers/{created['id']}/cancel").status_code == 409


def test_cancel_paid_transfer_is_409():
    assert client.patch("/transfers/1/cancel").status_code == 409  # seed: PAID


def test_cancel_unknown_transfer_is_404():
    assert client.patch("/transfers/999999/cancel").status_code == 404


def test_list_customer_transfers_newest_first():
    r = client.get("/customers/1/transfers")
    assert r.status_code == 200
    dates = [t["createdAt"] for t in r.json()]
    assert dates == sorted(dates, reverse=True)


def test_list_customer_transfers_status_filter():
    r = client.get("/customers/1/transfers?status=PAID")
    assert r.status_code == 200
    assert len(r.json()) >= 1
    assert all(t["status"] == "PAID" for t in r.json())


def test_list_invalid_status_filter():
    assert client.get("/customers/1/transfers?status=BOGUS").status_code == 400


def test_list_unknown_customer_is_404():
    assert client.get("/customers/9999/transfers").status_code == 404


def test_list_customer_with_no_transfers_is_empty():
    r = client.get("/customers/4/transfers")  # Nyasha never sent one
    assert r.status_code == 200
    assert r.json() == []