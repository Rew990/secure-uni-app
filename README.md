# secure-uni-app

A small university records app (FastAPI + SQLite) built to show security and privacy controls:
Argon2 passwords, JWT login with roles, TOTP MFA, rate limiting, AES-GCM field encryption,
HTTPS through Caddy, and a k-anonymised export of the student table.

## Run it locally

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and fill in the two secrets:

```bash
python -c "import secrets;print(secrets.token_urlsafe(48))"                      # -> JWT_SECRET
python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"    # -> FIELD_ENCRYPTION_KEY
```

Start the app, then open http://127.0.0.1:8000 (UI) or http://127.0.0.1:8000/docs (API):

```bash
uvicorn app.main:app --reload
```

With `SEED_DEMO_USERS=true` the demo accounts are created on start:

| Username   | Password         | Role       |
|------------|------------------|------------|
| admin      | Admin@12345      | admin      |
| instructor | Instructor@12345 | instructor |
| student    | Student@12345    | student (S1001) |

## Tests

```bash
pytest -v
```

## Roles

| Route | admin | instructor | student |
|-------|:-----:|:----------:|:-------:|
| POST /auth/login, /auth/reset-password (5/minute) | yes | yes | yes |
| GET /auth/me, POST /auth/mfa/setup, /auth/mfa/verify | yes | yes | yes |
| GET, POST, PATCH /users | yes | no | no |
| GET /students | yes | yes | no |
| POST /students | yes | no | no |
| PATCH /students/{id}/gpa | no | yes | no |
| GET /students/me | no | no | yes |
| POST /materials (PDF, PPTX, DOCX) | no | yes | no |
| GET /materials, /materials/{id}/download | no | yes | yes |
| GET /anonymized | yes | yes | no |
| POST /anonymized/import | yes | no | no |

A missing or expired token gives 401; a valid token with the wrong role gives 403.

## Security controls

- **Passwords:** Argon2 hashes (`app/security/passwords.py`).
- **Login:** JWT (HS256, 30-minute expiry), checked by `require_role()` on every route.
- **MFA:** TOTP with a QR code; the secret is stored encrypted (`app/security/mfa.py`).
- **Rate limiting:** login, MFA verify and password reset allow 5 requests a minute (SlowApi).
- **Encryption at rest:** the national ID and MFA secret use AES-256-GCM. The national ID is bound
  to its student number (associated data), so a ciphertext copied to another row won't decrypt.
- **HTTPS:** Caddy terminates TLS, redirects HTTP to HTTPS and adds HSTS and other security headers.

## k-anonymity

```bash
python -m anonymization.k_anonymity --k 3
```

This removes direct identifiers, generalises age, ZIP code and gender until every class has at
least k rows, prints the Discernibility Metric for each level and an l-diversity / t-closeness
report, and writes `anonymization/output/anonymised.csv`. An admin then loads it with
`POST /anonymized/import`.

## Docker + HTTPS

```bash
mkcert -install
mkcert -cert-file certs/cert.pem -key-file certs/key.pem localhost 127.0.0.1
docker compose up --build
```

Open https://localhost/docs. The app container is not published to the host; only Caddy (ports 80
and 443) is. The database lives in the `app_data` volume.