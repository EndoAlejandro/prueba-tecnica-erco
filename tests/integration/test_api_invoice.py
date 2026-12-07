def test_calculate_invoice(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 2478, "year": 2023, "month": 9}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["service_id"] == 2478
    values = {c["name"]: c["value"] for c in body["concepts"]}
    assert values == {
        "EA": "400620.71",
        "EC": "17425.45",
        "EE1": "-400620.71",
        "EE2": "-174350.73",
    }
    assert body["total"] == "-156925.28"


def test_ee2_has_no_rate(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 2478, "year": 2023, "month": 9}
    )

    ee2 = response.json()["concepts"][3]
    assert ee2["name"] == "EE2"
    assert ee2["rate"] is None


def test_calculate_invoice_unknown_service(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 9999, "year": 2023, "month": 9}
    )

    assert response.status_code == 404


def test_calculate_invoice_invalid_month(client):
    response = client.post(
        "/calculate-invoice", json={"service_id": 2478, "year": 2023, "month": 13}
    )

    assert response.status_code == 422
