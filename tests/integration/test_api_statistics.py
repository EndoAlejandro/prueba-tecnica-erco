from decimal import Decimal


def test_client_statistics(client):
    response = client.get("/client-statistics/2478")

    assert response.status_code == 200
    body = response.json()
    assert body["hours"] == 720
    assert body["first_hour"] == "2023-09-01T00:00:00"
    assert body["last_hour"] == "2023-09-30T23:00:00"
    assert body["consumption"]["total"] == "562.97"
    assert body["consumption"]["max"] == "7.1500"
    assert body["consumption"]["peak_hour"] == "2023-09-25T15:00:00"
    assert body["injection"]["total"] == "727.88"
    assert body["injection"]["peak_hour"] == "2023-09-16T14:00:00"
    # it injected more than it consumed
    assert body["net_balance"] == "-164.91"


def test_client_statistics_with_date_range(client):
    response = client.get(
        "/client-statistics/2478",
        params={"start": "2023-09-01T00:00:00", "end": "2023-09-02T00:00:00"},
    )

    body = response.json()
    assert body["hours"] == 24
    assert body["last_hour"] == "2023-09-01T23:00:00"


def test_client_statistics_unknown_service(client):
    assert client.get("/client-statistics/9999").status_code == 404


def test_client_statistics_range_without_data(client):
    response = client.get("/client-statistics/2478", params={"start": "2024-01-01T00:00:00"})

    assert response.status_code == 404


def test_system_load(client):
    response = client.get("/system-load")

    assert response.status_code == 200
    body = response.json()
    assert len(body["hours"]) == 720
    assert body["hours"][0]["timestamp"] == "2023-09-01T00:00:00"
    assert body["hours"][0]["services"] == 3
    assert body["peak_hour"]["timestamp"] == "2023-09-12T16:00:00"
    assert body["peak_hour"]["consumption"] == "77.9120"


def test_system_load_is_the_sum_of_all_services(client):
    hours = client.get("/system-load").json()["hours"]

    total = sum(Decimal(h["consumption"]) for h in hours)
    # 29768.37 + 381.77 + 562.97
    assert total.quantize(Decimal("0.01")) == Decimal("30713.11")


def test_system_load_with_date_range(client):
    response = client.get(
        "/system-load",
        params={"start": "2023-09-12T00:00:00", "end": "2023-09-13T00:00:00"},
    )

    body = response.json()
    assert len(body["hours"]) == 24
    assert body["peak_hour"]["timestamp"] == "2023-09-12T16:00:00"


def test_system_load_without_data(client):
    response = client.get("/system-load", params={"start": "2024-01-01T00:00:00"})

    assert response.status_code == 200
    assert response.json() == {"hours": [], "peak_hour": None}
