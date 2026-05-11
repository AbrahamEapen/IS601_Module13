# IS601 Module 13 – FastAPI Calculator with JWT Auth

A FastAPI application featuring JWT-based user authentication and a calculation history dashboard, backed by PostgreSQL and containerised with Docker.

---

## Table of Contents

1. [Requirements](#requirements)
2. [Running the Project](#running-the-project)
   - [With Docker Compose (recommended)](#with-docker-compose-recommended)
   - [Without Docker (local dev)](#without-docker-local-dev)
3. [Front-End Pages](#front-end-pages)
4. [API Endpoints](#api-endpoints)
5. [Running Tests](#running-tests)
   - [Unit Tests](#unit-tests)
   - [Integration Tests](#integration-tests)
   - [E2E Tests (Playwright)](#e2e-tests-playwright)
6. [CI/CD Pipeline](#cicd-pipeline)
7. [Docker Hub](#docker-hub)

---

## Requirements

| Tool | Version |
|------|---------|
| Python | 3.10+ |
| Docker & Docker Compose | Latest |
| PostgreSQL | 17 (provided via Docker) |

---

## Running the Project

### With Docker Compose (recommended)

```bash
# Clone and enter the project directory
git clone <repository-url>
cd IS601_Module13/module13_is601

# Start all services (FastAPI app, PostgreSQL, PgAdmin)
docker compose up --build
```

The app will be available at **http://localhost:8000**.  
PgAdmin is available at **http://localhost:5050** (admin@example.com / admin).

To stop:

```bash
docker compose down
```

### Without Docker (local dev)

```bash
cd IS601_Module13/module13_is601

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate.bat    # Windows

# Install dependencies
pip install -r requirements.txt

# Set required environment variable (update credentials as needed)
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/fastapi_db"
export JWT_SECRET_KEY="your-secret-key"

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Front-End Pages

| URL | Description |
|-----|-------------|
| `http://localhost:8000/` | Home page |
| `http://localhost:8000/register` | User registration form |
| `http://localhost:8000/login` | User login form |
| `http://localhost:8000/dashboard` | Calculation dashboard (requires login) |
| `http://localhost:8000/docs` | Interactive Swagger API docs |

### Register (`/register`)

- Fields: **Username**, **Email**, **First Name**, **Last Name**, **Password**, **Confirm Password**
- Client-side checks: email format, password ≥ 8 chars with uppercase, lowercase, digit, and special character; password match
- On success: shows confirmation message and redirects to `/login`

### Login (`/login`)

- Fields: **Email**, **Password**
- Client-side checks: email format, non-empty fields
- On success: stores JWT in `localStorage` and redirects to `/dashboard`
- On failure: displays "Invalid username or password" error

---

## API Endpoints

### Auth

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/auth/register` | Register a new user; returns 201 with user data |
| `POST` | `/auth/login` | Login with email/password; returns JWT tokens or 401 |
| `POST` | `/auth/token` | OAuth2 form-based login (for Swagger UI) |

**Register payload:**

```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "password": "SecurePass123!",
  "confirm_password": "SecurePass123!"
}
```

**Login payload:**

```json
{
  "username": "john@example.com",
  "password": "SecurePass123!"
}
```

Returns access token, refresh token, expiry, and user details.

### Calculations (all require `Authorization: Bearer <token>`)

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/calculations` | Create a calculation |
| `GET` | `/calculations` | List all calculations for the current user |
| `GET` | `/calculations/{id}` | Get a specific calculation |
| `PUT` | `/calculations/{id}` | Update a calculation's inputs |
| `DELETE` | `/calculations/{id}` | Delete a calculation |

Supported calculation types: `addition`, `subtraction`, `multiplication`, `division`.

---

## Running Tests

All tests assume a PostgreSQL instance is reachable at the `DATABASE_URL` environment variable.

```bash
cd IS601_Module13/module13_is601
source venv/bin/activate
export DATABASE_URL="postgresql://user:password@localhost:5432/mytestdb"
```

### Unit Tests

Tests for the core arithmetic operations (`add`, `subtract`, `multiply`, `divide`):

```bash
pytest tests/unit/ --cov=app --cov-report=term-missing
```

### Integration Tests

Tests for the database models, authentication logic, and API endpoints:

```bash
pytest tests/integration/ -v
```

### E2E Tests (Playwright)

End-to-end browser tests that spin up the FastAPI server and interact with the actual HTML pages.

**First-time setup — install Playwright browsers:**

```bash
playwright install --with-deps chromium
```

**Run all E2E tests:**

```bash
pytest tests/e2e/ -v
```

**What the E2E tests cover:**

| Test | Type | Description |
|------|------|-------------|
| `test_register_valid_data_shows_success` | Positive | Fills the register form with valid data, confirms success message |
| `test_login_valid_credentials_shows_success` | Positive | Logs in with correct credentials, confirms success and JWT in localStorage |
| `test_register_short_password_shows_error` | Negative | Short password triggers client-side error without hitting the server |
| `test_login_wrong_password_shows_error` | Negative | Wrong password → server 401 → error message shown in UI |
| `test_user_registration` | API | Registration via HTTP, validates response fields |
| `test_user_login` | API | Login via HTTP, validates token response fields |
| `test_create_calculation_*` | API | CRUD operations on calculations (addition, subtraction, multiplication, division) |

**Run all tests at once:**

```bash
pytest tests/ -v
```

---

## CI/CD Pipeline

The GitHub Actions workflow (`.github/workflows/test.yml`) runs on every push and pull request to `main`:

1. **test** – Starts a PostgreSQL service, installs dependencies, installs Playwright Chromium, then runs unit, integration, and E2E tests in sequence. Uploads JUnit XML results as an artifact.
2. **security** – Builds the Docker image and runs a Trivy vulnerability scan (CRITICAL/HIGH).
3. **deploy** – On `main` only: builds a multi-arch image (`linux/amd64`, `linux/arm64`) and pushes it to Docker Hub using `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` repository secrets.

**Required GitHub Secrets:**

| Secret | Description |
|--------|-------------|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token |

---

## Docker Hub

On a successful `main` branch run the CI/CD pipeline publishes:

```
<DOCKERHUB_USERNAME>/is601_module13:latest
<DOCKERHUB_USERNAME>/is601_module13:<git-sha>
```
