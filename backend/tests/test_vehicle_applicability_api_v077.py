from fastapi.testclient import TestClient
from app import main


def test_applicability_check_is_public_and_fails_closed():
    client = TestClient(main.app)
    payload = {"make":"Toyota","model":"Corolla","year":2005,"engine_code":"1ZZ-FE","market_code":"GCC"}
    response = client.post("/v1/vehicle/applicability/check", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "blocked"
    assert response.json()["technical_data_allowed"] is False
    assert "SERVER_APPROVED_FITMENT_REGISTRY_NOT_AVAILABLE" in response.json()["blockers"]


def test_applicability_check_fails_closed_even_when_client_claims_verified():
    # The API suite fixture initializes the authenticated client in test_api.py;
    # create a local isolated auth DB using its established setup.
    from test_api import ApiSafetyTests
    ApiSafetyTests.setUpClass()
    try:
        client = ApiSafetyTests.client
        headers = ApiSafetyTests.headers
        payload = {"make":"Toyota","model":"Corolla","year":2005,"engine_code":"1ZZ-FE",
                   "market_code":"GCC","chassis_code":"ZZE121","vin_identity_verified":True,
                   "exact_wiring_diagram_ref":"OEM-RM821E","exact_wiring_diagram_verified":True}
        response = client.post("/v1/vehicle/applicability/check", json=payload, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "blocked"
        assert data["technical_data_allowed"] is False
        assert "SERVER_APPROVED_FITMENT_REGISTRY_NOT_AVAILABLE" in data["blockers"]
        assert data["client_declarations_are_approval_evidence"] is False
    finally:
        ApiSafetyTests.tearDownClass()


def test_applicability_check_rejects_invalid_year():
    client = TestClient(main.app)
    payload = {"make":"Toyota","model":"Corolla","year":1800,"engine_code":"1ZZ-FE","market_code":"GCC"}
    assert client.post("/v1/vehicle/applicability/check", json=payload).status_code == 422
