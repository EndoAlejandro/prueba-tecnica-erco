import pytest

BODY = {"service_id": 2478, "year": 2023, "month": 9}


@pytest.mark.parametrize(
    "concept, quantity, value",
    [
        ("ea", "562.97", "400620.71"),
        ("ec", "727.88", "17425.45"),
        ("ee1", "562.97", "-400620.71"),
        ("ee2", "164.91", "-174350.73"),
    ],
)
def test_calculate_each_concept(client, concept, quantity, value):
    response = client.post(f"/calculate-concept/{concept}", json=BODY)

    assert response.status_code == 200
    body = response.json()
    assert body["concept"]["name"] == concept.upper()
    assert body["concept"]["quantity"] == quantity
    assert body["concept"]["value"] == value


def test_only_ee2_has_excess_hours(client):
    ea = client.post("/calculate-concept/ea", json=BODY).json()
    ee2 = client.post("/calculate-concept/ee2", json=BODY).json()

    assert ea["excess_hours"] is None
    assert len(ee2["excess_hours"]) > 0
    # the first hour with excess only counts the part above the consumption
    first = ee2["excess_hours"][0]
    assert first["timestamp"] == "2023-09-22T11:00:00"
    assert first["quantity"].startswith("1.48")


def test_ee2_without_excess_has_no_hours(client):
    # service 3222 consumes more than it injects
    response = client.post(
        "/calculate-concept/ee2", json={"service_id": 3222, "year": 2023, "month": 9}
    )

    body = response.json()
    assert body["concept"]["value"] == "0.00"
    assert body["excess_hours"] == []


def test_unknown_concept(client):
    response = client.post("/calculate-concept/xx", json=BODY)

    assert response.status_code == 422


def test_unknown_service(client):
    response = client.post(
        "/calculate-concept/ea", json={"service_id": 9999, "year": 2023, "month": 9}
    )

    assert response.status_code == 404
