# Authentication and Profile Service

A REST API where users sign up, log in and manage their own profile. Login uses JSON Web Tokens (JWT), passwords are hashed with scrypt, and data is stored in SQLite.

## Features

- User registration and login
- Salted scrypt password hashing
- JWT authentication with expiry (60 minutes by default)
- Logout that revokes the token on the server
- Create, read and update your own profile
- Input validation with clear field-level messages
- One JSON error format for the whole API
- Automated tests and an end-to-end check script

## Technologies

| Part | Choice |
|---|---|
| Language | Python 3.10+ |
| Web framework | Flask |
| Database | SQLite (built into Python) |
| Tokens | PyJWT (HS256) |
| Password hashing | Werkzeug (scrypt) |
| Validation | Pydantic |
| Tests | pytest |

## Project structure

```
app/
  __init__.py        app factory
  config.py          environment settings
  database.py        SQLite connection and tables
  errors.py          error handling
  validators.py      input rules
  routes/            URL to controller mapping
  controllers/       request logic
  models/            SQL queries
  middleware/auth.py JWT creation and checking
tests/               automated tests
scripts/             end-to-end check against a running server
run.py               starts the server
```

## Installation

```bash
git clone <your-repository-url>
cd auth-profile-service
python -m venv .venv
```

Activate the virtual environment:

```bash
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows (Command Prompt)
.venv\Scripts\Activate.ps1       # Windows (PowerShell)
```

Install the packages:

```bash
pip install -r requirements-dev.txt
```

On macOS / Linux you may need `python3` instead of `python` to create the virtual environment.

## Configuration

```bash
cp .env.example .env             # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the printed value after `SECRET_KEY=` in `.env`. The app will not start without a key of at least 32 characters.

| Variable | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | none (required) | Signs the tokens |
| `TOKEN_EXPIRES_MINUTES` | `60` | Token lifetime |
| `PORT` | `5000` | Server port |
| `DATABASE_PATH` | `data/app.db` | SQLite file |

## Database setup

Nothing to install. The database file and tables are created when the server first starts.

| Table | Columns |
|---|---|
| `users` | id, email (unique), password_hash, created_at |
| `profiles` | user_id, full_name, bio, phone, location, date_of_birth, website, created_at, updated_at |
| `revoked_tokens` | jti, expires_at |

To reset all data, stop the server and delete the `data` folder.

## Run the server

```bash
python run.py
```

The API is now at `http://127.0.0.1:5000`.

## API endpoints

| Method | Path | Token needed | Purpose | Success |
|---|---|---|---|---|
| GET | `/health` | No | Server check | 200 |
| POST | `/api/v1/auth/register` | No | Sign up | 201 |
| POST | `/api/v1/auth/login` | No | Get a token | 200 |
| GET | `/api/v1/auth/me` | Yes | Current user | 200 |
| POST | `/api/v1/auth/logout` | Yes | Revoke this token | 204 |
| POST | `/api/v1/profile` | Yes | Create profile | 201 |
| GET | `/api/v1/profile` | Yes | Get profile | 200 |
| PATCH | `/api/v1/profile` | Yes | Update some fields | 200 |

Send the token as `Authorization: Bearer <token>`.

### Input rules

| Field | Rule |
|---|---|
| `email` | Valid address, not case sensitive |
| `password` | 8 to 128 characters, at least one letter and one number |
| `full_name` | 2 to 100 characters, required to create a profile |
| `bio` | Up to 500 characters |
| `phone` | 8 to 20 characters: digits, spaces, hyphens, optional leading `+` |
| `location` | Up to 100 characters |
| `date_of_birth` | `YYYY-MM-DD`, from 1900 to today |
| `website` | Starts with `http://` or `https://`, up to 200 characters |

In a PATCH request, only the fields you send are changed. Send `null` to clear an optional field.

## Request and response examples

These `curl` commands work on macOS, Linux and Git Bash.

### Register

```bash
curl -X POST http://127.0.0.1:5000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "asha@example.com", "password": "Secret123"}'
```

```json
{"user": {"id": 1, "email": "asha@example.com", "created_at": "2026-01-15T10:00:00Z"}}
```

### Login

```bash
curl -X POST http://127.0.0.1:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "asha@example.com", "password": "Secret123"}'
```

```json
{"access_token": "<token>", "token_type": "Bearer", "expires_in": 3600}
```

Save the token for the next commands:

```bash
TOKEN="paste-token-here"
```

### Create profile

```bash
curl -X POST http://127.0.0.1:5000/api/v1/profile \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"full_name": "Asha Rao", "location": "Pune"}'
```

```json
{"profile": {"user_id": 1, "full_name": "Asha Rao", "bio": null, "phone": null, "location": "Pune", "date_of_birth": null, "website": null, "created_at": "2026-01-15T10:01:00Z", "updated_at": "2026-01-15T10:01:00Z"}}
```

### Get profile

```bash
curl http://127.0.0.1:5000/api/v1/profile -H "Authorization: Bearer $TOKEN"
```

Returns the same shape as above.

### Update profile

```bash
curl -X PATCH http://127.0.0.1:5000/api/v1/profile \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"bio": "Backend developer"}'
```

Returns the updated profile.

### Logout

```bash
curl -i -X POST http://127.0.0.1:5000/api/v1/auth/logout -H "Authorization: Bearer $TOKEN"
```

Returns `204 No Content`. The same token now gets `401`.

### Errors

```json
{"error": {"code": "validation_error", "message": "Some fields are invalid.",
           "details": [{"field": "phone", "message": "Value error, Enter a valid phone number, e.g. +91 98765 43210"}]}}
```

| Status | Meaning |
|---|---|
| 400 | Body is not a JSON object |
| 401 | Wrong login, or token missing, invalid, expired or logged out |
| 404 | Route or profile not found |
| 405 | Method not allowed |
| 409 | Email or profile already exists |
| 413 | Request body over 16 KB |
| 422 | A field is invalid |
| 500 | Server error (details are only logged) |

## Testing

Automated tests (use a temporary database, no server needed):

```bash
python -m pytest
```

End-to-end check (start the server first, then use a second terminal):

```bash
python scripts/smoke_test.py
```

## Security notes and limitations

- Passwords are stored only as salted scrypt hashes and never returned.
- Login gives the same error for a wrong password and an unknown email. Registration does report that an email is taken.
- All SQL values are passed as parameters.
- `run.py` starts Flask's development server. For real deployment, use a production WSGI server behind HTTPS.
- Not included: rate limiting, refresh tokens, email verification and password reset.
