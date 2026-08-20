import pytest
from httpx import AsyncClient

# ── Helper ────────────────────────────────────────────────────────────

async def _get_auth_token(client: AsyncClient, email: str = "analyzer@example.com") -> str:
    """Register and log in a user, returning their JWT access token."""
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "securepass123",
        "full_name": "Data Analyzer",
    })
    login_resp = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "securepass123",
    })
    return login_resp.json()["access_token"]


# ── Analysis Endpoints Tests ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_full_analysis_workflow(async_client: AsyncClient):
    token = await _get_auth_token(async_client)

    # 1. Upload a dataset to get a valid version ID
    csv_content = (
        "id,age,score,gender\n"
        "1,25,85.5,Male\n"
        "2,30,90.0,female\n"
        "3,22,60.2,Female\n"
    )
    file_payload = ("test_analysis_data.csv", csv_content.encode("utf-8"), "text/csv")
    
    upload_response = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Analysis Test CSV"},
        files={"file": file_payload},
    )
    assert upload_response.status_code == 201
    upload_data = upload_response.json()
    dataset_id = upload_data["id"]
    version_id = upload_data["latest_version"]["id"]

    # 2. Trigger analysis
    analyze_response = await async_client.post(
        f"/api/v1/datasets/{dataset_id}/analyze",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "version_id": version_id,
            "detect_anomalies": True,
            "detect_drift": False,
            "missing_threshold": 0.20
        }
    )
    assert analyze_response.status_code == 201, analyze_response.text
    job_data = analyze_response.json()
    assert job_data["status"] == "completed"

    # 3. Retrieve Quality result
    quality_response = await async_client.get(
        f"/api/v1/datasets/{dataset_id}/quality",
        headers={"Authorization": f"Bearer {token}"},
        params={"version_id": version_id}
    )
    assert quality_response.status_code == 200
    q_data = quality_response.json()
    assert "overall_score" in q_data
    assert "completeness_score" in q_data

    # 4. Retrieve Issues
    issues_response = await async_client.get(
        f"/api/v1/datasets/{dataset_id}/quality/issues",
        headers={"Authorization": f"Bearer {token}"},
        params={"version_id": version_id}
    )
    assert issues_response.status_code == 200
    assert isinstance(issues_response.json(), list)

    # 5. Retrieve Anomalies
    anomalies_response = await async_client.get(
        f"/api/v1/datasets/{dataset_id}/anomalies",
        headers={"Authorization": f"Bearer {token}"},
        params={"version_id": version_id}
    )
    assert anomalies_response.status_code == 200
    a_data = anomalies_response.json()
    assert "anomaly_count" in a_data
    assert "anomaly_pct" in a_data

    # 6. Retrieve Recommendations
    recs_response = await async_client.get(
        f"/api/v1/datasets/{dataset_id}/recommendations",
        headers={"Authorization": f"Bearer {token}"},
        params={"version_id": version_id}
    )
    assert recs_response.status_code == 200
    r_data = recs_response.json()
    assert isinstance(r_data, list)
