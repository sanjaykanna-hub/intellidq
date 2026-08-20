# IntelliDQ — Security Specification

> **Version**: 0.1.0

---

## 1. Authentication

### 1.1 Password Security
- Passwords are hashed using **bcrypt** via passlib with a cost factor of 12
- Passwords are NEVER stored in plaintext
- Passwords are NEVER logged
- Passwords are NEVER returned in API responses
- Minimum password length: 8 characters (enforced at API level)

### 1.2 JWT Tokens
- Algorithm: HS256
- Secret key: minimum 64-byte randomly generated hex string
- Token lifetime: configurable via `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 60 minutes)
- Tokens contain: `sub` (user_id), `email`, `exp` (expiry timestamp)
- Tokens are validated on every protected request
- Expired tokens are rejected with HTTP 401

### 1.3 Token Storage (Frontend)
- Tokens are stored in `localStorage`
- On 401 response from any API call, the token is cleared and the user is redirected to /login
- **Future consideration**: httpOnly cookie storage for production deployment

---

## 2. Authorization

### 2.1 Resource Ownership
- Every dataset is owned by the user who uploaded it (`user_id` FK)
- Users can only access their own datasets
- Ownership is checked in the **service layer** before any operation
- If a user attempts to access another user's dataset, a `ForbiddenException` (HTTP 403) is raised

### 2.2 Role System
- `analyst`: Default role — can upload, view, analyze, repair own datasets
- `engineer`: Same as analyst + can manage shared resources
- `admin`: Can manage all users and datasets (future: admin API)

---

## 3. File Upload Security

Uploaded files are treated as **untrusted input**.

### 3.1 Extension Whitelist
Only `.csv` and `.xlsx` are accepted. Files with other extensions are rejected before any content is read.

### 3.2 MIME Type Validation
The MIME type is checked against allowed types:
- CSV: `text/csv`, `application/csv`, `text/plain`
- XLSX: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`

MIME type is checked using `python-magic` (reads file magic bytes) — not the Content-Type header from the browser, which can be spoofed.

### 3.3 Size Limit
- Maximum upload size: configurable via `MAX_UPLOAD_SIZE_MB` (default: 100 MB)
- Enforced before the file is processed

### 3.4 Filename Sanitization
- **The original filename is NEVER used for storage**
- A UUID is generated for each uploaded file: `{uuid}.{extension}`
- The original filename is stored in the database for display purposes only
- Upload directory is outside the web root

### 3.5 Content Validation
After passing extension/MIME/size checks:
- CSV: attempt to parse with pandas (with encoding detection)
- XLSX: attempt to open with openpyxl
- If parsing fails, the file is rejected and deleted
- The parsed dataframe structure is validated (at least 1 row, at least 1 column)

### 3.6 No Execution
Uploaded files are NEVER executed. They are read-only by the analysis engines.

---

## 4. SQL Injection Protection

- All database access uses **SQLAlchemy ORM** with parameterized queries
- Raw SQL is NEVER used in application code
- User-supplied values are NEVER concatenated into SQL strings

---

## 5. CORS Configuration

- Allowed origins are configured via `BACKEND_CORS_ORIGINS` environment variable
- In development: `http://localhost:5173`
- In production: restrict to the actual frontend domain
- CORS headers are applied by FastAPI CORSMiddleware

---

## 6. Secret Management

- ALL secrets are in environment variables (never hardcoded)
- The `.env` file is in `.gitignore`
- The `.env.example` file contains only placeholder values, never real secrets
- Secrets required:
  - `SECRET_KEY` — JWT signing key (64-byte hex, randomly generated)
  - `POSTGRES_PASSWORD` — Database password
  - `REDIS_URL` — Redis connection string (if password-protected)

### Generating a SECRET_KEY
```bash
python -c "import secrets; print(secrets.token_hex(64))"
```

---

## 7. Error Handling

- Stack traces are NEVER exposed in API error responses
- Error responses contain: `error` (exception class), `error_code` (string identifier), `message` (user-friendly), `request_id`
- All exceptions are caught at the route level by registered exception handlers
- Unexpected exceptions return HTTP 500 with a generic message: "An internal error occurred."
- All errors are logged server-side with full stack traces for debugging

---

## 8. Logging Security

- Request logging includes: method, path, status code, duration, request_id, user_id (if authenticated)
- Passwords are NEVER logged
- API tokens are NEVER logged
- Raw dataset contents are NOT logged (only metadata: row count, column count, etc.)
- Personally identifiable information (PII) in datasets is NOT logged

---

## 9. Dependencies

- All dependencies are pinned in `requirements.txt`
- Dependencies should be reviewed for known CVEs before deployment
- Recommended: run `pip-audit` or `safety check` as part of CI/CD

---

## 10. Future Security Improvements (Not Yet Implemented)

- [ ] Rate limiting on authentication endpoints (prevent brute force)
- [ ] httpOnly cookie token storage (replace localStorage)
- [ ] File upload virus scanning (ClamAV integration)
- [ ] Database connection encryption (SSL)
- [ ] Audit logging (who accessed what, when)
- [ ] Admin API with separate authentication
- [ ] CSP headers
- [ ] HSTS

---

*Last updated: 2026-08-19*
