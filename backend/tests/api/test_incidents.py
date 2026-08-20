import pytest
from httpx import AsyncClient

async def _get_auth_token(client: AsyncClient, email: str = "incident@example.com") -> str:
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "securepass123",
        "full_name": "Incident Tester",
    })
    login_resp = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "securepass123",
    })
    return login_resp.json()["access_token"]

async def test_incident_lifecycle(async_client: AsyncClient):
    token = await _get_auth_token(async_client)
    
    # 1. Upload dataset with 100% missing values in 'age' column to trigger critical issues
    csv_content = (
        "id,age,score\n"
        "1,,80.0\n"
        "2,,85.0\n"
        "3,,90.0\n"
    )
    up_resp = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Bad Quality Dataset", "description": "Has high missing rates"},
        files={"file": ("bad_data.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert up_resp.status_code == 201
    dataset_id = up_resp.json()["id"]
    version_id = up_resp.json()["latest_version"]["id"]
    
    # 2. Trigger analysis (which will generate quality issues and auto-generate an incident)
    anal_resp = await async_client.post(
        f"/api/v1/datasets/{dataset_id}/analyze",
        headers={"Authorization": f"Bearer {token}"},
        json={"version_id": version_id}
    )
    assert anal_resp.status_code == 201

    
    # 3. Check that incident is listed
    inc_resp = await async_client.get(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert inc_resp.status_code == 200
    incidents = inc_resp.json()
    assert len(incidents) > 0
    
    # Check details of the first incident
    incident = incidents[0]
    assert incident["status"] == "open"
    assert incident["severity"] in ("HIGH", "CRITICAL")
    assert incident["dataset_name"] == "Bad Quality Dataset"
    incident_id = incident["id"]
    
    # 4. Update the incident status to 'resolved'
    patch_resp = await async_client.patch(
        f"/api/v1/incidents/{incident_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "resolved", "resolution": "Fixed upstream database ingestion pipeline."}
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "resolved"
    assert patch_resp.json()["resolution"] == "Fixed upstream database ingestion pipeline."
    assert patch_resp.json()["resolved_at"] is not None
