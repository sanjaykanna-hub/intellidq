"""
Dataset Ingestion API tests.

Covers:
- Uploading valid CSV files
- Uploading valid Excel (XLSX) files
- Unauthorized uploads (no token)
- Ingestion schema profiling (inferred types, stats, column positions)
- Unsupported file formats (MIME check)
- Listing and fetching datasets/versions
"""
import io
import pytest
from httpx import AsyncClient

# ── Helper ────────────────────────────────────────────────────────────

async def _get_auth_token(client: AsyncClient, email: str = "uploader@example.com") -> str:
    """Register and log in a user, returning their JWT access token."""
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "securepass123",
        "full_name": "Data Uploader",
    })
    login_resp = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "securepass123",
    })
    return login_resp.json()["access_token"]


# ── Ingestion Tests ───────────────────────────────────────────────────

async def test_upload_csv_success(async_client: AsyncClient):
    token = await _get_auth_token(async_client)
    
    # 1. Create a dummy CSV file in memory
    csv_content = (
        "id,age,score,joined_date,active\n"
        "1,25,85.5,2026-01-01,true\n"
        "2,30,90.0,2026-02-15,false\n"
        "3,22,60.2,,true\n"
    )
    file_payload = ("test_dataset.csv", csv_content.encode("utf-8"), "text/csv")
    
    # 2. Perform upload
    response = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "My Ingested CSV", "description": "Testing pandas profiling"},
        files={"file": file_payload},
    )
    
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "My Ingested CSV"
    assert data["description"] == "Testing pandas profiling"
    assert data["status"] == "active"
    assert "id" in data
    
    # Check latest version metadata
    version = data["latest_version"]
    assert version["version_number"] == 1
    assert version["row_count"] == 3
    assert version["column_count"] == 5
    assert version["file_format"] == "csv"
    assert "checksum" in version


async def test_upload_excel_success(async_client: AsyncClient):
    # Skip excel test if openpyxl isn't available or if writing Excel in memory is hard,
    # but we can write a valid empty xlsx using pandas or just test mock xlsx.
    # To test actual Excel format parsing we can use pandas to create one in-memory:
    try:
        import openpyxl
    except ImportError:
        pytest.skip("openpyxl not installed, skipping xlsx parsing test")
        
    token = await _get_auth_token(async_client, "excel@example.com")
    
    # Create simple excel in memory
    import pandas as pd
    df = pd.DataFrame({"name": ["Alice", "Bob"], "age": [20, 25]})
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    excel_buffer.seek(0)
    
    file_payload = ("test.xlsx", excel_buffer.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    
    response = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Excel Dataset"},
        files={"file": file_payload},
    )
    assert response.status_code == 201, response.text
    assert response.json()["latest_version"]["row_count"] == 2
    assert response.json()["latest_version"]["column_count"] == 2


async def test_upload_unauthorized(async_client: AsyncClient):
    csv_content = "col1,col2\n1,2\n"
    file_payload = ("test.csv", csv_content.encode("utf-8"), "text/csv")
    
    response = await async_client.post(
        "/api/v1/datasets/upload",
        data={"name": "Bad Upload"},
        files={"file": file_payload},
    )
    assert response.status_code == 401


async def test_upload_invalid_mime_type(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "mime@example.com")
    
    # Send a text file disguised as a CSV, but with invalid contents that python-magic or MIME check catches,
    # wait, python-magic reads the file bytes. If it's pure text, text/plain is allowed for csv,
    # but application/pdf is definitely not allowed! Let's send a fake PDF:
    pdf_content = b"%PDF-1.4 ... fake pdf content ..."
    file_payload = ("fake.csv", pdf_content, "application/pdf")
    
    response = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Spoofed CSV"},
        files={"file": file_payload},
    )
    assert response.status_code in (415, 422)  # Unsupported media type


async def test_get_datasets_list(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "list@example.com")
    
    # Upload one dataset
    csv_content = "a,b\n1,2\n"
    await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Dataset 1"},
        files={"file": ("d1.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    
    # Get list
    response = await async_client.get(
        "/api/v1/datasets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Dataset 1"


async def test_get_dataset_detail_with_columns(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "detail@example.com")
    
    # Upload
    csv_content = "age,name\n25,Alice\n30,Bob\n"
    upload_resp = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Detail Dataset"},
        files={"file": ("detail.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]
    version_id = upload_resp.json()["latest_version"]["id"]
    
    # Get Detail
    detail_resp = await async_client.get(
        f"/api/v1/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_resp.status_code == 200
    assert len(detail_resp.json()["versions"]) == 1
    
    # Get Version Detail (with columns and schema stats)
    version_resp = await async_client.get(
        f"/api/v1/datasets/{dataset_id}/versions/{version_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert version_resp.status_code == 200
    columns = version_resp.json()["columns"]
    assert len(columns) == 2
    
    # Validate column inferred schemas
    col_names = [col["name"] for col in columns]
    assert "age" in col_names
    assert "name" in col_names
    
    age_col = next(c for c in columns if c["name"] == "age")
    assert age_col["inferred_type"] == "numerical"
    assert age_col["stats"]["min"] == 25.0
    assert age_col["stats"]["max"] == 30.0


async def test_rename_dataset(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "rename@example.com")
    
    # 1. Upload initial dataset
    csv_content = "col1,col2\n1,2\n"
    up_resp = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Initial Name"},
        files={"file": ("file.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    dataset_id = up_resp.json()["id"]
    
    # 2. Rename it
    rename_resp = await async_client.patch(
        f"/api/v1/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "New Renovated Name"}
    )
    assert rename_resp.status_code == 200
    assert rename_resp.json()["name"] == "New Renovated Name"


async def test_delete_dataset(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "delete@example.com")
    
    # 1. Upload dataset
    csv_content = "col1,col2\n1,2\n"
    up_resp = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "To Delete"},
        files={"file": ("file.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    dataset_id = up_resp.json()["id"]
    
    # 2. Delete it
    del_resp = await async_client.delete(
        f"/api/v1/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert del_resp.status_code == 204
    
    # 3. Retrieve list and verify it is not returned (since list filters out archived status or details status)
    list_resp = await async_client.get(
        "/api/v1/datasets",
        headers={"Authorization": f"Bearer {token}"}
    )
    # The get datasets list filters out soft-deleted datasets (with status 'archived' in repository)
    assert len(list_resp.json()) == 0


async def test_upload_dataset_version(async_client: AsyncClient):
    token = await _get_auth_token(async_client, "version@example.com")
    
    # 1. Upload version 1
    csv_content_v1 = "age,score\n25,80.0\n"
    up_resp = await async_client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"name": "Versioning Dataset"},
        files={"file": ("v1.csv", csv_content_v1.encode("utf-8"), "text/csv")},
    )
    dataset_id = up_resp.json()["id"]
    assert up_resp.json()["latest_version"]["version_number"] == 1
    
    # 2. Upload version 2
    csv_content_v2 = "age,score\n30,85.0\n35,90.0\n"
    v2_resp = await async_client.post(
        f"/api/v1/datasets/{dataset_id}/versions",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("v2.csv", csv_content_v2.encode("utf-8"), "text/csv")},
    )
    assert v2_resp.status_code == 201
    assert v2_resp.json()["latest_version"]["version_number"] == 2
    assert v2_resp.json()["latest_version"]["row_count"] == 2

