# Secure User Management API — FastAPI, SQLAlchemy and PostgreSQL

## 1. Project Overview

This project was developed as part of the Module 10 assignment for the MS in Computer Science program at NJIT.

The objective of this project is to build a secure user management application using FastAPI, SQLAlchemy, Pydantic and PostgreSQL. The application supports user registration, password hashing, password verification, input validation and secure database operations.

The project also demonstrates automated testing, Docker containerization, vulnerability scanning and automated CI/CD deployment using GitHub Actions and Docker Hub.

## 2. Repository Links

- GitHub: https://github.com/rajaramnpatil/python-orm
- Docker Hub: https://hub.docker.com/r/rajaramnpatil/python-orm
- Successful CI/CD execution: https://github.com/rajaramnpatil/python-orm/actions/runs/46791915627

## 3. Project Features

### User Management and Security

- SQLAlchemy ORM-based User model.
- Unique username and email database constraints.
- Automatic user creation timestamps.
- Pydantic schemas for request and response validation.
- Secure password hashing using bcrypt.
- Password verification and authentication.
- bcrypt cost factor of 12.
- Password length and UTF-8 byte-length validation.
- Email format validation.
- Username validation and normalization.
- Protection against exposing passwords and password hashes in API responses.
- Secure validation error responses.
- Duplicate username and email handling.

### Database Management

- PostgreSQL relational database.
- SQLAlchemy database engine and session management.
- Database connection pooling.
- Database connection health checks.
- Automatic database table initialization.
- Database connection retry mechanism using Tenacity.
- Transaction management and rollback.
- Persistent PostgreSQL storage using Docker volumes.
- Database configuration using environment variables.
- Protection of sensitive database parameters in SQLAlchemy logs.

### FastAPI Application

- REST API endpoints for user registration and authentication.
- Application health endpoint.
- Database readiness endpoint.
- Application startup and shutdown management using FastAPI lifespan.
- Interactive Swagger API documentation.
- Structured application logging.
- Appropriate HTTP status codes and exception handling.

### Calculator Operations

The project also includes reusable calculator operations implemented during the development process.

- Addition
- Subtraction
- Multiplication
- Division
- Operation registry
- Numeric input validation
- Exception handling

Calculator operations are implemented and tested independently of the user management API.

### Automated Testing

- Unit testing using pytest.
- Integration testing.
- Real PostgreSQL database integration testing.
- Test data generation using Faker.
- FastAPI endpoint testing.
- Database constraint and transaction testing.
- Password hashing and authentication testing.
- Centralized pytest configuration.
- Automated statement and branch coverage enforcement.
- HTML and XML coverage reports.

### Containerization and CI/CD

- Dockerized FastAPI application.
- Docker Compose configuration for FastAPI and PostgreSQL.
- Non-root application container.
- Container health checks.
- Persistent database volumes.
- Automated GitHub Actions testing.
- Trivy vulnerability scanning.
- Automated Docker Hub publishing.
- AMD64 and ARM64 image builds.
- Docker registry build caching.
- Image tagging using latest and Git commit SHA.

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application development |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| SQLAlchemy | Object-Relational Mapping |
| PostgreSQL 17 | Relational database |
| psycopg2 | PostgreSQL database connectivity |
| Pydantic | Data validation and serialization |
| Pydantic Settings | Application configuration |
| bcrypt | Password hashing and verification |
| Tenacity | Database connection retry mechanism |
| pytest | Automated testing |
| pytest-cov | Code coverage |
| Faker | Test data generation |
| httpx2 | HTTP client support for application testing |
| Docker | Application containerization |
| Docker Compose | Multi-container management |
| Git | Source code version control |
| GitHub Actions | CI/CD automation |
| Trivy | Container vulnerability scanning |
| Docker Buildx | Multi-architecture image builds |
| Docker Hub | Container image registry |

## 5. Application Architecture

The application follows a modular architecture that separates API endpoints, business logic, data validation, database models and database connectivity.

```text
Client / Swagger UI
         |
         v
    FastAPI API
         |
         v
   Pydantic Schemas
         |
         v
 User Business Logic
         |
         +---- bcrypt Password Security
         |
         v
    SQLAlchemy ORM
         |
         v
     PostgreSQL
```

This separation makes the application easier to maintain, test and extend.

## 6. Project Structure

```text
python-orm/
├── .github/
│   └── workflows/
│       └── test.yml
├── app/
│   ├── auth/
│   │   ├── __init__.py
│   │   └── dependencies.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py
│   ├── operations/
│   │   └── __init__.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── user.py
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   └── database_init.py
├── tests/
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── test_database.py
│   │   ├── test_dependencies.py
│   │   ├── test_schema_base.py
│   │   ├── test_user.py
│   │   ├── test_user_auth.py
│   │   └── test_postgres.py
│   ├── unit/
│   │   ├── __init__.py
│   │   └── test_calculator.py
│   ├── __init__.py
│   └── conftest.py
├── .dockerignore
├── .env.sample
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── LICENSE
├── main.py
├── pytest.ini
├── README.md
└── requirements.txt
```

## 7. SQLAlchemy User Model

The User model represents the users table in PostgreSQL.

| Column | Data Type | Constraints |
|---|---|---|
| id | Integer | Primary key |
| username | String(50) | Unique, not null |
| email | String(255) | Unique, not null |
| password_hash | String(255) | Not null |
| created_at | DateTime | Not null, automatically generated |

Database-level unique constraints prevent duplicate usernames and email addresses.

Passwords are never stored as plain text.

## 8. Pydantic Schemas

The application uses separate schemas for incoming requests and outgoing responses.

### UserCreate

Used for registering new users.

- username
- email
- password

### UserRead

Used for returning user information.

- id
- username
- email
- created_at

The password and password_hash fields are intentionally excluded.

### UserLogin

Used for verifying user credentials.

- username
- password

The schemas validate incoming data before it reaches the business logic and database layers.

## 9. Password Security

The application uses bcrypt to securely hash and verify passwords.

- Passwords are hashed before database storage.
- bcrypt generates a salt for password hashing.
- The hashing cost factor is 12.
- Passwords exceeding bcrypt's 72-byte limit are rejected.
- Password hashes are excluded from API responses.
- Incorrect passwords are rejected.
- Invalid or malformed password hashes are handled safely.

Password verification compares the supplied password against the stored bcrypt hash.

The application demonstrates secure credential verification. Token-based authentication, authorization and rate limiting are outside the current assignment scope.

## 10. Prerequisites

Install the following tools before running the project locally:

- Python 3.14
- Git
- Docker
- Docker Compose

Python is required for running automated tests locally. Docker can run the application without installing Python dependencies directly on the host.

## 11. Local Setup

Clone the GitHub repository:

```bash
git clone https://github.com/rajaramnpatil/python-orm.git
cd python-orm
```

Create a Python virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
```

Verify installed dependencies:

```bash
python -m pip check
```

## 12. Environment Configuration

Create the local environment configuration:

```bash
cp .env.sample .env
```

Update the .env file with the required configuration.

```dotenv
APP_NAME="Secure User Management API"
APP_ENV=development
DEBUG=false
LOG_LEVEL=INFO

DB_HOST=localhost
DB_PORT=5433
DB_NAME=FastAPI_db
DB_USER=postgres
DB_PASSWORD=replace_with_your_password

WEB_PORT=8000
POSTGRES_HOST_PORT=5433
```

Replace the example database password with a suitable password before starting the application.

The .env file is excluded from Git to protect sensitive configuration.

Inside Docker Compose, the application connects to PostgreSQL using the service name db and internal port 5432.

The host uses port 5433 to connect to PostgreSQL.

## 13. Running with Docker Compose

Build and start the application and PostgreSQL containers:

```bash
docker compose up -d --build --wait
```

Verify container status:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs web
```

View PostgreSQL logs:

```bash
docker compose logs db
```

Access the application:

- Application: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/health
- Readiness: http://localhost:8000/ready

Stop the containers:

```bash
docker compose down
```

PostgreSQL data is preserved in a named Docker volume.

## 14. Running FastAPI Locally

Start only the PostgreSQL container:

```bash
docker compose up -d --wait db
```

If the Docker Compose web service is already running, stop it to release port 8000:

```bash
docker compose stop web
```

Activate the Python virtual environment:

```bash
source venv/bin/activate
```

Start FastAPI:

```bash
python -m uvicorn main:app --reload
```

Open http://localhost:8000/docs to access the interactive API documentation.

## 15. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application information |
| GET | /health | Application health check |
| GET | /ready | Database readiness check |
| POST | /users | Register a new user |
| POST | /auth/verify | Verify user credentials |
| GET | /docs | Swagger API documentation |
| GET | /redoc | ReDoc API documentation |

### Register a User

```bash
curl -i -X POST http://localhost:8000/users \
    -H "Content-Type: application/json" \
    -d '{
        "username": "test_user",
        "email": "test@example.com",
        "password": "TestPassword@123"
    }'
```

Expected HTTP status: 201 Created.

The response includes user information without the password or password hash.

### Verify User Credentials

```bash
curl -i -X POST http://localhost:8000/auth/verify \
    -H "Content-Type: application/json" \
    -d '{
        "username": "test_user",
        "password": "TestPassword@123"
    }'
```

Expected HTTP status: 200 OK.

### API Error Handling

| Scenario | HTTP Status |
|---|---|
| Successful registration | 201 Created |
| Successful authentication | 200 OK |
| Invalid credentials | 401 Unauthorized |
| Duplicate username | 409 Conflict |
| Duplicate email | 409 Conflict |
| Invalid email | 422 Unprocessable Entity |
| Invalid password length | 422 Unprocessable Entity |
| Unexpected database error | 500 Internal Server Error |
| Database unavailable during readiness check | 503 Service Unavailable |

## 16. PostgreSQL Database Verification

Connect to PostgreSQL:

```bash
docker exec -it postgres_db \
    psql -U postgres -d FastAPI_db
```

List database tables:

```sql
\dt
```

View registered users without exposing password hashes:

```sql
SELECT id, username, email, created_at
FROM users;
```

Verify the password hash format:

```sql
SELECT
    username,
    LEFT(password_hash, 7) AS hash_prefix,
    LENGTH(password_hash) AS hash_length
FROM users;
```

The expected bcrypt hash prefix is `$2b$12$`, and the expected hash length is 60 characters.

Exit PostgreSQL:

```sql
\q
```

## 17. Automated Testing

The project includes unit tests, integration tests and real PostgreSQL integration tests.

Start the PostgreSQL container before running the complete test suite:

```bash
docker compose up -d --wait db
```

Initialize the database if required:

```bash
python -c "from app.database_init import initialize_database; initialize_database()"
```

Run all automated tests:

```bash
python -m pytest
```

The centralized pytest configuration automatically enables:

- Statement coverage.
- Branch coverage.
- Missing statement reporting.
- HTML coverage reporting.
- XML coverage reporting.
- Mandatory 100% coverage threshold.

Run tests without real PostgreSQL integration tests:

```bash
python -m pytest -m "not postgres"
```

Run only real PostgreSQL integration tests:

```bash
python -m pytest -m postgres --no-cov
```

The PostgreSQL integration tests use transactions and savepoints to isolate test data and roll back test changes.

These tests must only be executed against a local development or testing database, never a production database.

## 18. Test Results and Code Coverage

The complete automated test suite successfully passed on the local development environment and through GitHub Actions.

| Metric | Result |
|---|---|
| Total automated tests | 316 |
| Passed tests | 316 |
| Failed tests | 0 |
| Executable statements | 311 |
| Missed statements | 0 |
| Branch paths | 48 |
| Partially covered branches | 0 |
| Statement coverage | 100% |
| Branch coverage | 100% |
| Required coverage threshold | 100% |

### Coverage by Module

| Module | Coverage |
|---|---|
| app/auth/__init__.py | 100% |
| app/auth/dependencies.py | 100% |
| app/config.py | 100% |
| app/database.py | 100% |
| app/database_init.py | 100% |
| app/models/__init__.py | 100% |
| app/models/user.py | 100% |
| app/operations/__init__.py | 100% |
| app/schemas/__init__.py | 100% |
| app/schemas/base.py | 100% |
| app/schemas/user.py | 100% |
| main.py | 100% |
| **Total** | **100%** |

Coverage reports are generated in:

```text
htmlcov/index.html
coverage.xml
```

## 19. Docker Containerization

The application uses the Python 3.14 slim Bookworm base image.

The Dockerfile includes:

- Operating system package updates.
- Python dependency installation.
- Dependency consistency verification.
- Removal of pip from the runtime environment.
- Non-root application execution.
- Application health checks.
- Environment-based configuration.
- Minimal application source files in the container.

Docker Compose manages the FastAPI and PostgreSQL services using a shared Docker network.

PostgreSQL uses a persistent named volume to preserve database records across container restarts.

## 20. Container Security Scanning

Trivy is used to identify vulnerabilities in Docker images.

The security scanning policy includes:

- HIGH severity vulnerabilities.
- CRITICAL severity vulnerabilities.
- Failure of the security job when matching vulnerabilities with available fixes are detected.

During development, vulnerabilities were identified in Debian operating system packages and a setuptools version listed in pip's vendored dependency metadata.

The following improvements were implemented:

- Updated operating system packages during Docker builds.
- Updated Python packaging tools and dependencies.
- Verified dependency consistency using pip check.
- Removed pip after application dependency installation.

The local Docker image and the downloaded Docker Hub image successfully passed the configured Trivy security scan with exit code 0.

The current policy excludes vulnerabilities without available fixes. A successful scan does not mean that the image is completely free from all vulnerabilities.

## 21. GitHub Actions CI/CD Pipeline

The automated CI/CD workflow is defined in:

```text
.github/workflows/test.yml
```

The pipeline runs when changes are pushed to main, when pull requests target main and when manually triggered.

```text
GitHub Push
     |
     v
  Test Job
     |
     v
 Security Job
     |
     v
  Deploy Job
     |
     v
  Docker Hub
```

### Job 1 — Test

- Configure Python.
- Start a PostgreSQL service container.
- Install application dependencies.
- Verify dependency consistency.
- Initialize the PostgreSQL database.
- Execute all automated tests.
- Enforce 100% code coverage.
- Upload test and coverage reports.

### Job 2 — Security

- Build the Docker image.
- Execute Trivy vulnerability scanning.
- Fail the pipeline when vulnerabilities matching the security policy are detected.

### Job 3 — Deploy

- Execute only after the security job succeeds and the main branch condition is satisfied.
- Configure QEMU and Docker Buildx.
- Authenticate with Docker Hub.
- Build AMD64 and ARM64 images.
- Publish the images to Docker Hub.
- Tag images using latest and Git commit SHA.
- Maintain registry build caching.

Docker Hub authentication uses GitHub repository secrets:

```text
DOCKERHUB_USERNAME
DOCKERHUB_TOKEN
```

No Docker Hub credentials are stored in the source code.

### Successful CI/CD Results

| Job | Result | Duration |
|---|---|---|
| Test | Successful | 1 minute |
| Security | Successful | 1 minute |
| Deploy | Successful | 5 minutes |

All three GitHub Actions jobs passed successfully.

## 22. Docker Hub Deployment

Docker Hub repository:

https://hub.docker.com/r/rajaramnpatil/python-orm

Download the published application image:

```bash
docker pull rajaramnpatil/python-orm:latest
```

Inspect supported image architectures:

```bash
docker buildx imagetools inspect \
    rajaramnpatil/python-orm:latest
```

The deployment workflow is configured to publish images for:

- linux/amd64
- linux/arm64

The latest tag identifies the most recently published image. The Git commit SHA tag provides source code version traceability.

## 23. Running the Published Docker Hub Image

The published application requires a running PostgreSQL database.

Start the PostgreSQL service:

```bash
docker compose up -d --wait db
```

Stop the locally built application service if it is running:

```bash
docker compose stop web
```

Download the published application image:

```bash
docker pull rajaramnpatil/python-orm:latest
```

Run the published image using the existing PostgreSQL Docker network:

```bash
docker run -d \
    --name fastapi_published \
    --network "$(docker inspect postgres_db --format '{{range $name, $config := .NetworkSettings.Networks}}{{$name}}{{end}}')" \
    --env-file .env \
    -e DB_HOST=db \
    -e DB_PORT=5432 \
    -p 127.0.0.1:8000:8000 \
    rajaramnpatil/python-orm:latest
```

This command assumes the PostgreSQL container is connected to the single Docker network created by the project's Docker Compose configuration.

Verify application startup:

```bash
docker logs fastapi_published
```

Verify application health and database readiness:

```bash
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/ready
```

Expected responses:

```json
{"status":"healthy"}
```

```json
{"status":"ready"}
```

Remove the published application container after testing:

```bash
docker stop fastapi_published
docker rm fastapi_published
```

Restore the original Docker Compose environment:

```bash
docker compose up -d --wait
```

## 24. Published Image Verification Results

The actual Docker Hub image was downloaded, security scanned, executed and tested with PostgreSQL.

| Validation | Result |
|---|---|
| Docker Hub image download | Passed |
| Published image security scan | Passed |
| Runtime pip removal | Verified |
| FastAPI application startup | Passed |
| PostgreSQL connectivity | Passed |
| Database initialization | Passed |
| Root endpoint | Passed |
| Application health | Passed |
| Database readiness | Passed |
| User registration | Passed |
| Valid password authentication | Passed |
| Invalid password rejection | Passed |
| Duplicate username handling | Passed |
| Duplicate email handling | Passed |
| Invalid email validation | Passed |
| Invalid password validation | Passed |
| Sensitive password information protection | Passed |
| PostgreSQL password hash verification | Passed |
| Test record cleanup | Passed |
| Docker Compose environment restoration | Passed |
| Final automated regression testing | Passed |

The published image successfully demonstrated the required user management functionality.

## 25. Git Development Strategy

The project was developed incrementally using Git feature branches.

Each implementation feature followed the following development process:

1. Create a local feature branch.
2. Implement the feature.
3. Develop automated tests.
4. Execute feature and regression tests.
5. Verify code coverage.
6. Commit the implementation.
7. Merge the feature branch into main using an explicit merge commit.
8. Push main to GitHub.
9. Verify GitHub Actions results once CI/CD was configured.

Feature branches and merge commits were retained to preserve the complete development history.

## 26. Acknowledgments

I would like to thank Professor Keith Williams for his guidance and for providing the opportunity to gain practical experience with Python application development, relational databases, ORM, secure password management, automated testing, containerization and CI/CD.

This assignment was completed as part of the Barclays MS in Computer Science Fall 2026 cohort at NJIT.

## 27. Author

Rajaram Patil
