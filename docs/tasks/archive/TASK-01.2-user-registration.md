# TASK-01.2: User Registration Endpoint (`POST /api/v1/auth/register/`)

- **Epic:** [EPIC-01: Authentication & User Management](../epics/EPIC-01-auth-and-users.md)
- **API Contract:** [docs/contracts/auth.md](../../contracts/auth.md#1-user-registration)
- **Status:** Done
- **Component:** Django Monolith (`monolith/apps/users/`, `monolith/config/settings.py`, `monolith/config/urls.py`)
- **Methodology:** Strict TDD (Tests First -> Implementation -> Verification)

---

## 1. Objective & Context

Implement the unified public user registration endpoint (`POST /api/v1/auth/register/`) for both Web and Mobile clients, returning `201 Created` with public user fields (`id`, `email`, `username`) without issuing JWT tokens automatically.

### Design Decisions
- **`LANGUAGE_CODE = "en-us"`:** Switch `LANGUAGE_CODE` in `monolith/config/settings.py` so Django/DRF validation messages match the English API contract and future FastAPI microservices.
- **Case-Insensitive Email Uniqueness:** Normalize incoming emails via `value.strip().lower()` and validate uniqueness via `User.objects.filter(email__iexact=...).exists()` inside `RegisterSerializer` without altering `CustomUserManager`.
- **Start Flat, Split on Growth:** Start with flat layered files (`monolith/apps/users/views.py`, `monolith/apps/users/serializers.py`, `monolith/apps/users/tests/test_views.py`) and split any file into a package (`views/`, `serializers/`, `tests/test_views/`) only once it exceeds ~100–150 lines or accumulates multiple distinct responsibilities.
- **Public Endpoint Isolation:** Explicitly set `authentication_classes = []` and `permission_classes = [AllowAny]` on `RegisterView` so stale cookies or headers never block registration once `DualJWTAuthentication` is enabled.
- **OpenAPI Schema:** Keep `@extend_schema` inline in `monolith/apps/users/views.py` with `OpenApiResponse` and `OpenApiExample` for `400 Bad Request` (extracting to `schemas.py` only if bloated).

---

## 2. Strict TDD Execution Plan

> [!IMPORTANT]
> **Strict TDD Rule:** Step 1 (writing tests) and Step 2 (confirming test failure) **must** be executed before writing serializers, views, or URL routes.

### Step 1: Write Failing Tests (`RED`)
Create `monolith/apps/users/tests/test_views.py` covering the following test cases via `APIClient` against `/api/v1/auth/register/`:
- [x] `test_register_success`: Returns `201 Created` with exact keys `{"id", "email", "username"}` (no password or tokens), creates an active non-staff user in DB with an `argon2$` password hash.
- [x] `test_register_normalizes_email_to_lowercase`: Normalizes `"  User.Test@Example.COM  "` to `"user.test@example.com"` in DB and response.
- [x] `test_register_duplicate_email_case_insensitive_returns_400`: Rejects duplicate email in a different case with `400 Bad Request` (`"email": ["A user with that email already exists."]`).
- [x] `test_register_duplicate_username_returns_400`: Rejects duplicate username with `400 Bad Request` (`"username": ["A user with that username already exists."]`).
- [x] `test_register_password_mismatch_returns_400`: Rejects mismatched `password` / `password_confirm` with `400 Bad Request` (`"password_confirm": ["Passwords do not match."]`).
- [x] `test_register_weak_passwords_rejected`: Parametrized check rejecting short, numeric-only, common, and attribute-similar passwords with `400 Bad Request` (`"password"`).
- [x] `test_register_invalid_username_rejected`: Parametrized check rejecting `<5` chars, non-ASCII, spaces, and disallowed symbols with `400 Bad Request` (`"username"`).
- [x] `test_register_invalid_email_format_returns_400`: Rejects malformed email with `400 Bad Request` (`"email"`).
- [x] `test_register_missing_required_fields_returns_400`: Empty `{}` payload returns `400 Bad Request` with errors for `email`, `username`, `password`, and `password_confirm`.
- [x] `test_register_ignores_privilege_escalation_fields`: Passing `is_staff=True` or `is_superuser=True` still creates a standard user (`is_staff=False`, `is_superuser=False`).
- [x] `test_register_endpoint_in_openapi_schema`: `GET /api/schema/` returns `200 OK` and includes `/api/v1/auth/register/`.

### Step 2: Verify Failure (`VERIFY RED`)
- [x] Run `uv run --directory monolith pytest apps/users/tests/test_views.py` and confirm the tests fail as expected.

### Step 3: Implementation (`GREEN`)
- [x] Update `LANGUAGE_CODE = "en-us"` in `monolith/config/settings.py`.
- [x] Create `monolith/apps/users/serializers.py` (`UserPublicSerializer` with read-only `id`, `email`, `username` and `RegisterSerializer` with email normalization/uniqueness, `password_confirm` check, `validate_password`, and `User.objects.create_user`).
- [x] Implement `RegisterView` in `monolith/apps/users/views.py` (`authentication_classes = []`, `permission_classes = [AllowAny]`, and inline `@extend_schema`).
- [x] Create `monolith/apps/users/urls.py` (`app_name = "users"`, `register/`) and mount `path("api/v1/auth/", include("users.urls"))` in `monolith/config/urls.py`.

### Step 4: Verification & Quality Checks (`REFACTOR & VERIFY`)
- [x] Run `uv run --directory monolith pytest` and confirm all tests pass (`GREEN`) with coverage >= 80%.
- [x] Run `uv run --directory monolith python manage.py check` and `uv run --directory monolith python manage.py makemigrations --check --dry-run`.
- [x] Run `uv run --directory monolith python manage.py spectacular --validate --fail-on-warn` and confirm zero warnings/errors.
- [x] Run `uv run ruff check . --fix`, `uv run ruff format .`, and `uv run pre-commit run --all-files`.

---

## 3. Acceptance Criteria (Definition of Done)

- [x] `POST /api/v1/auth/register/` behaves strictly according to [docs/contracts/auth.md](../../contracts/auth.md#1-user-registration).
- [x] Clean flat layered files (`views.py`, `serializers.py`, `tests/test_views.py`) are in place, respecting the 100–150 line split threshold.
- [x] `drf-spectacular` generates valid OpenAPI schema for `/api/v1/auth/register/` with zero warnings.
- [x] Full pytest suite passes with >= 80% coverage.
- [x] Zero lint or formatting issues from Ruff and `pre-commit`.

---

## 4. Execution Log

- *2026-11-28:* Task specification created. Ready for TDD Step 1 (`RED`).
- *2026-11-30:* Step 1 (`RED`) — Created `monolith/apps/users/tests/test_views.py` covering all registration happy paths, validation failures, privilege escalation, and OpenAPI schema checks.
- *2026-11-30:* Step 2 (`VERIFY RED`) — Confirmed `pytest` failed on all 17 registration test cases (`404 Not Found` / missing OpenAPI path).
- *2026-11-30:* Step 3 (`GREEN`) — Configured `LANGUAGE_CODE = "en-us"`, implemented `UserPublicSerializer`, `RegisterSerializer`, `RegisterView` with `@extend_schema`, and mounted `users.urls` under `/api/v1/auth/`.
- *2026-11-30:* Step 4 (`VERIFY` & Review Refinements) — Extracted shared `api_client` fixture to `monolith/conftest.py`, eliminated duplicate `UniqueValidator` SQL query on `email`, added `max_length=128` and non-whitespace password validation, enforced `trim_whitespace=False` on `username`, added OpenAPI `201` description and request/error examples, compacted `test_views.py` to 133 lines, and verified `37 passed` (`100.00%` coverage), `manage.py check`, `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn`, `ruff`, and `pre-commit run --all-files`.
