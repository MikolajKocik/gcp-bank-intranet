from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    # Act
    response = client.get("/health")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
