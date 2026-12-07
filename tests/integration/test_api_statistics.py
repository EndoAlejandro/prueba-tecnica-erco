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


def test_system_load_by_hour(client):
    response = client.get("/system-load/by-hour")

    assert response.status_code == 200
    body = response.json()
    assert [h["hour"] for h in body["hours"]] == list(range(24))
    assert all(h["days"] == 30 for h in body["hours"])
    assert body["peak_hour"] == {"hour": 17, "average_consumption": "54.06", "days": 30}


def test_system_load_by_hour_is_the_average_of_the_system_load(client):
    hours = client.get("/system-load").json()["hours"]
    at_17 = [Decimal(h["consumption"]) for h in hours if h["timestamp"].endswith("T17:00:00")]

    by_hour = client.get("/system-load/by-hour").json()["hours"]

    average = sum(at_17) / len(at_17)
    assert by_hour[17]["average_consumption"] == str(average.quantize(Decimal("0.01")))


def test_system_load_by_hour_of_one_day_is_the_load_of_that_day(client):
    params = {"start": "2023-09-12T00:00:00", "end": "2023-09-13T00:00:00"}
    load = client.get("/system-load", params=params).json()

    by_hour = client.get("/system-load/by-hour", params=params).json()

    assert all(h["days"] == 1 for h in by_hour["hours"])
    # the peak of that day was at 16:00 with 77.9120 kWh
    assert by_hour["peak_hour"]["hour"] == 16
    assert by_hour["peak_hour"]["average_consumption"] == "77.91"
    assert load["peak_hour"]["consumption"] == "77.9120"


def test_system_load_by_hour_without_data(client):
    response = client.get("/system-load/by-hour", params={"start": "2024-01-01T00:00:00"})

    assert response.status_code == 200
    assert response.json() == {"hours": [], "peak_hour": None}
