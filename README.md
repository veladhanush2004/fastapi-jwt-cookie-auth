# Fullstack Login App

A small full-stack user authentication app. Users can register, log in with a username or email, and view their profile on a protected page. The JWT lives only in an HttpOnly cookie, and the browser never sends the plain-text password.

- **Backend:** FastAPI, SQLAlchemy 2.0, PostgreSQL, bcrypt, PyJWT, slowapi
- **Frontend:** React 19, React Router, Vite

## Features

- Register with a username, email, and password
- Log in with either username or email
- Password is hashed in the browser (PBKDF2-SHA256) before it is sent, so the request payload never contains the raw password
- The server bcrypt-hashes the received hash again before storing it
- JWT access token delivered in an **HttpOnly cookie** (JavaScript cannot read it, and it is never in a response body)
- Protected `/me` endpoint that requires the cookie
- `/logout` endpoint that clears the cookie
- Rate limiting per client IP on `/register` and `/login` (slowapi)
- Dummy-hash comparison on login for unknown users, which reduces timing differences
- Consistent JSON error responses with error codes, with all exception handlers kept in `src/utils/exception_handler.py`

## Project Structure

```
.
├── Frontend/
│   ├── vite.config.js           # Dev server and /api proxy to the backend
│   └── src/
│       ├── main.jsx             # React entry point
│       ├── App.jsx              # Routes
│       ├── App.css
│       ├── api.js               # fetch wrapper (sends cookies)
│       ├── hashPassword.js      # Browser-side PBKDF2 password hashing
│       └── pages/               # Login, Register, Home
└── src/
    ├── main.py                  # App setup, CORS, limiter, registers handlers
    ├── settings.py              # Environment config (reads .env in project root)
    ├── requirements.txt
    ├── routers/                 # API endpoints
    ├── services/                # Business logic (hashing, JWT)
    ├── repositories/            # Database session, User table, queries
    ├── models/                  # Pydantic request/response models
    ├── migrations/              # Table creation script
    └── utils/
        ├── custom_exception.py  # Exception classes
        ├── error_codes.py       # Error codes, HTTP statuses, messages
        ├── exception_handler.py # All global exception handlers
        └── rate_limiter.py      # slowapi Limiter instance
```

The backend follows a layered design: **router → service → repository**. Routers handle HTTP, services hold business rules, and repositories contain only database queries.

## Prerequisites

- Python **3.10 or newer**
- Node.js and npm
- A running PostgreSQL server with an empty database created for this app

## Backend Setup

All backend commands run from the project root (the folder that contains `src/` and `Frontend/`).

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```

2. Install dependencies:

   ```bash
   pip install -r src/requirements.txt
   ```

3. Create a `.env` file in the project root:

   ```env
   DB_HOST=localhost
   DB_PORT=5432
   DB_USERNAME=your_db_user
   DB_NAME=your_db_name
   DB_PASSWORD=your_db_password

   JWT_SECRET_KEY=replace-with-a-long-random-string

   # Optional (defaults shown)
   JWT_ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   COOKIE_NAME=access_token
   COOKIE_SECURE=false
   COOKIE_SAMESITE=lax
   ```

   Generate a strong secret with:

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

4. Create the database tables:

   ```bash
   python -m src.migrations.create_table
   ```

5. Start the API:

   ```bash
   uvicorn src.main:app --reload
   ```

   The API runs at `http://127.0.0.1:8000`. Interactive docs are at `http://127.0.0.1:8000/docs`.

## Frontend Setup

```bash
cd Frontend
npm install
npm run dev
```

The app runs at `http://localhost:5173`. Start the backend first.

During development, Vite proxies every `/api` request to `http://127.0.0.1:8000` (see `vite.config.js`), so the browser treats the frontend and API as the same site and the auth cookie works without extra setup. The backend also allows CORS from `localhost:5173` and `127.0.0.1:5173` with credentials.

## How the Password Is Handled

1. In the browser, `hashPassword.js` derives a 64-character hex string from the password using PBKDF2-SHA256 (100,000 iterations, fixed app salt).
2. Only that hash is sent as `password_hash`. The raw password never appears in the request.
3. The server validates that it is exactly 64 lowercase hex characters, then runs bcrypt on it (with its own random salt) and stores the result in the `password` column.
4. On login the browser repeats step 1 and the server checks it against the stored bcrypt hash.

Because the password rules cannot be checked on the server (it only sees a hash), the minimum length of 8 characters is checked in the browser in `Register.jsx`.

> The client-side hash hides the plain-text password from request logs and the network tab, but it effectively becomes the password. It does **not** replace HTTPS, which you still need in production.

## API Reference

Base path: `/api/v1/users`

### `POST /register`

Create a new account. Rate limit: **3 requests per minute** per IP.

```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password_hash": "<64 hex characters>"
}
```

| Field         | Rules                                                |
| ------------- | ---------------------------------------------------- |
| username      | 3–25 characters: letters, digits, underscore (stored lowercase) |
| email         | Valid email address (stored lowercase)               |
| password_hash | Exactly 64 lowercase hex characters                  |

Unknown fields are rejected.

Response `201 Created`:

```json
{ "success": true, "message": "your credentials have been saved" }
```

### `POST /login`

Log in with a username or an email. Rate limit: **5 requests per minute** per IP.

```json
{
  "identifier": "john_doe",
  "password_hash": "<64 hex characters>"
}
```

Response `200 OK`, with the JWT set in an HttpOnly cookie (not in the body):

```json
{ "success": true, "message": "user logged in successfully" }
```

### `POST /logout`

Clears the auth cookie.

Response `200 OK`:

```json
{ "success": true, "message": "logged out successfully" }
```

### `GET /me`

Return the logged-in user. Requires the auth cookie, which the browser sends automatically.

Response `200 OK`:

```json
{
  "success": true,
  "user": {
    "user_id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "created_at": "2026-11-25T10:00:00Z"
  }
}
```

### Error Format

All errors share one shape:

```json
{
  "success": false,
  "error_code": "AUTH_4003",
  "message": "invalid token",
  "details": []
}
```

`details` is included only for validation errors, as a list of `{ "field", "issue" }` items.

| Code        | HTTP | Meaning                                   |
| ----------- | ---- | ----------------------------------------- |
| USR_001     | 409  | Username already exists                   |
| USR_002     | 409  | Email already exists                      |
| USR_003     | 401  | Invalid credentials                       |
| USR_004     | 400  | Validation error                          |
| USR_005     | 500  | Internal server error                     |
| USR_006     | 500  | Database error                            |
| USR_007     | 429  | Too many requests (see `Retry-After`)     |
| AUTH_4001   | 403  | User account is inactive                  |
| AUTH_4002   | 401  | Token has expired                         |
| AUTH_4003   | 401  | Invalid token                             |
| AUTH_4004   | 401  | Not authenticated (no cookie)             |

## How Authentication Works

1. On login, the server verifies the password hash with bcrypt and issues a JWT containing the user ID (`sub`), username, issued-at, and expiry.
2. The JWT is set as an HttpOnly cookie (`Path=/`, `SameSite` and `Secure` from settings, lifetime equal to the token expiry). It is not returned in the response body, so JavaScript and the Network tab's response view never expose it.
3. On the Home page the frontend calls `/me` with `credentials: "include"`. The server reads the cookie, decodes the token, loads the user, and rejects expired, tampered, or inactive-user tokens. On a 401 or 403 the frontend returns to the login page with the error message.
4. Logout calls `/logout`, and the server deletes the cookie.

## Rate Limiting

Limits are applied with [slowapi](https://github.com/laurentS/slowapi) using the client IP as the key:

| Route            | Limit        |
| ---------------- | ------------ |
| `POST /register` | 3 / minute   |
| `POST /login`    | 5 / minute   |

When a limit is hit, the API returns `429` with error code `USR_007` and a `Retry-After` header. Every request counts, not just failed ones.

- Counters are stored **in memory**, so they reset on restart and are not shared between workers. For production, pass `storage_uri="redis://..."` to `Limiter(...)` in `src/utils/rate_limiter.py`.
- Behind a reverse proxy (for example Render), the client IP is the proxy's address unless proxy headers are trusted. Run uvicorn with `--proxy-headers` and `--forwarded-allow-ips` set to your proxy, or every user will share one limit.

## Production Notes

- Keep `.env` out of version control (it is already in `.gitignore`).
- Serve everything over HTTPS and set `COOKIE_SECURE=true`.
- If the frontend and backend run on **different sites** (for example Vercel and Render), the cookie becomes cross-site. Either route `/api` through the frontend host with a rewrite or proxy, or set `COOKIE_SAMESITE=none` together with `COOKIE_SECURE=true`, set the frontend's `BASE_URL` to the backend URL, and update the CORS origins in `src/main.py`. With `SameSite=None`, add CSRF protection.
- Restrict CORS origins in `src/main.py` to your real frontend domain.
- Use a long random `JWT_SECRET_KEY` and a short `ACCESS_TOKEN_EXPIRE_MINUTES`.
