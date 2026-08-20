import httpx

r = httpx.post(
    "http://localhost:8000/api/v1/auth/register",
    json={
        "email": "testuser@example.com",
        "password": "securepassword123",
        "full_name": "Test User"
    }
)
print("Status Code:", r.status_code)
print("Response text:", r.text)
