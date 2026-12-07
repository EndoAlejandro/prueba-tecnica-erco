import pytest

from app.repositories.billing_repository import BillingRepository


def test_unknown_service_message(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 9999, "year": 2023, "month": 9}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Service 9999 not found"}


def test_month_without_data_message(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 2478, "year": 2024, "month": 1}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Service 2478 has no data for 2024-01"}


def test_missing_tariff_is_a_conflict(client, monkeypatch):
    # simulate a service whose tariff is not loaded in the database
    monkeypatch.setattr(BillingRepository, "get_tariff", lambda self, service: None)

    response = client.post(
        "/calculate-invoice", json={"service_id": 2478, "year": 2023, "month": 9}
    )

    assert response.status_code == 409
    assert "No tariff for market 1" in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        {"service_id": 2478, "year": 2023, "month": 0},
        {"service_id": 2478, "year": 1999, "month": 9},
        {"service_id": 0, "year": 2023, "month": 9},
        {"service_id": "abc", "year": 2023, "month": 9},
        {"year": 2023, "month": 9},
    ],
)
def test_invalid_invoice_request(client, body):
    response = client.post("/calculate-invoice", json=body)

    assert response.status_code == 422


def test_statistics_unknown_service_message(client):
    response = client.get("/client-statistics/9999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service 9999 not found"}


def test_statistics_invalid_service_id(client):
    assert client.get("/client-statistics/0").status_code == 422


@pytest.mark.parametrize("url", ["/client-statistics/2478", "/system-load", "/system-load/by-hour"])
def test_start_must_be_before_end(client, url):
    response = client.get(
        url, params={"start": "2023-09-10T00:00:00", "end": "2023-09-01T00:00:00"}
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "start must be before end"}


@pytest.mark.parametrize(
    "params",
    [
        {"start": "2023-09-01T00:00:00Z"},
        {"end": "2023-09-02T00:00:00-05:00"},
        # one with time zone and one without used to give a 500
        {"start": "2023-09-01T00:00:00Z", "end": "2023-09-02T00:00:00"},
    ],
)
@pytest.mark.parametrize("url", ["/client-statistics/2478", "/system-load", "/system-load/by-hour"])
def test_dates_with_time_zone_are_rejected(client, url, params):
    response = client.get(url, params=params)

    assert response.status_code == 422
    assert "must not include a time zone" in response.json()["detail"]


def test_date_without_time_is_accepted(client):
    response = client.get(
        "/client-statistics/2478", params={"start": "2023-09-01", "end": "2023-09-02"}
    )

    assert response.status_code == 200
    assert response.json()["hours"] == 24
