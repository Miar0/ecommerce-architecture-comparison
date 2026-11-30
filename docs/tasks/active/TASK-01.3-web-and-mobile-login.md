# TASK-01.3: Web & Mobile Login Endpoints (`POST /api/v1/auth/login/web/` & `/mobile/`)

- **Epic:** [EPIC-01: Authentication & User Management](../epics/EPIC-01-auth-and-users.md)
- **API Contract:** [docs/contracts/auth.md](../../contracts/auth.md#2-authentication-login)
- **Status:** Active
- **Component:** Django Monolith (`monolith/apps/users/`, `monolith/config/settings.py`, `monolith/pyproject.toml`)
- **Methodology:** Strict TDD (Tests First -> Implementation -> Verification)

---

## 1. Objective & Context

Implement the dual login endpoints for Web (`POST /api/v1/auth/login/web/`) and Mobile (`POST /api/v1/auth/login/mobile/`) clients using `djangorestframework-simplejwt` with `token_blacklist` tracking. Web login issues JWT tokens via secure `HttpOnly` cookies and returns public user data, whereas Mobile login returns the JWT token pair and public user data in the JSON response without setting cookies.

### Design Decisions
- **`djangorestframework-simplejwt` & `token_blacklist`:** Install `djangorestframework-simplejwt`, register `"rest_framework_simplejwt"` and `"rest_framework_simplejwt.token_blacklist"` in `THIRD_PARTY_APPS`, and configure `SIMPLE_JWT` (`ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)`, `REFRESH_TOKEN_LIFETIME = timedelta(days=7)`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`, `UPDATE_LAST_LOGIN = True`) so issued refresh tokens are persisted in `OutstandingToken` from the first login.
- **`AUTH_COOKIE` Configuration & `cookies.py`:** Configure `settings.AUTH_COOKIE` with `ACCESS_NAME = "access_token"`, `REFRESH_NAME = "refresh_token"`, `SECURE = not DEBUG`, `HTTP_ONLY = True`, `SAMESITE = "Lax"`, `ACCESS_PATH = "/"`, and `REFRESH_PATH = "/api/v1/auth/"` strictly matching [docs/contracts/auth.md](../../contracts/auth.md#21-web-login-cookie-based). In `monolith/apps/users/cookies.py`, `set_auth_cookies(response, access_token, refresh_token)` derives `max_age` dynamically from `rest_framework_simplejwt.settings.api_settings.ACCESS_TOKEN_LIFETIME` and `api_settings.REFRESH_TOKEN_LIFETIME`.
- **`LoginSerializer` Input Parity & `last_login`:** Declare `email = serializers.EmailField(max_length=255)` normalized via `value.strip().lower()` (`400` on invalid format) and `password` (`write_only=True`, `max_length=128`, `trim_whitespace=False`, `style={"input_type": "password"}`) to match `RegisterSerializer` and prevent Argon2 CPU DoS. Pass `request=self.context.get("request")` into `authenticate(...)`, raise `AuthenticationFailed("No active account found with the given credentials")` (`401`) on invalid credentials or `is_active=False`, and call `update_last_login(None, user)` only when `api_settings.UPDATE_LAST_LOGIN` is enabled.
- **`BaseLoginView` & `401 Unauthorized` Semantics:** Implement `BaseLoginView(APIView)` with `authentication_classes = []`, `permission_classes = [AllowAny]`, and overridden `get_authenticate_header(self, request) -> 'Bearer realm="api"'` so DRF returns `401 Unauthorized` (instead of converting `AuthenticationFailed` to `403 Forbidden`) while isolating login from stale cookies or `Authorization` headers once `DualJWTAuthentication` is enabled.
- **Modular Package Structure (`<= 100–150` lines per file):**
  - Split `monolith/apps/users/views.py` into `monolith/apps/users/views/` (`__init__.py`, `register.py`, `login.py`).
  - Extract `@extend_schema` decorators into `monolith/apps/users/schemas/` (`__init__.py`, `register.py`, `login.py` with shared `400`/`401` error definitions) per the De-clutter rule in `EPIC-01`.
  - Keep `monolith/apps/users/serializers.py` flat while `<= 150` lines (adding `LoginSerializer`, `TokenPairSerializer`, and `MobileLoginResponseSerializer`).
  - Extract cookie helpers into `monolith/apps/users/cookies.py` (`set_auth_cookies`) for reuse in `TASK-01.4` and `TASK-01.6`.
  - Split `monolith/apps/users/tests/test_views.py` into `monolith/apps/users/tests/test_views/` (`__init__.py`, `test_register.py` moved as-is at 163 lines without artificial refactoring, and `test_login.py` `<= 150` lines via parametrizing shared Web/Mobile scenarios).
- **OpenAPI `Set-Cookie` Documentation:** In `web_login_schema`, document the outgoing `Set-Cookie` headers (`access_token`, `refresh_token` and attributes `HttpOnly`, `SameSite=Lax`, `Path`, `Max-Age`, `Secure`) in the endpoint `description` and the `200` `OpenApiResponse.description`.
- **`UserFactory` Password Persistence Fix:** Replace `PostGenerationMethodCall("set_password", "testpass123")` + `skip_postgeneration_save = True` in `monolith/apps/users/tests/factories.py` with `password = factory.django.Password("testpass123")` so hashed passwords are saved to the DB on user creation.

---

## 2. Strict TDD Execution Plan

> [!IMPORTANT]
> **Strict TDD Rule:** Step 1 (writing tests) and Step 2 (confirming test failure) **must** be executed before installing `simplejwt` or writing serializers, cookies, schemas, views, or URL routes.

### Step 1: Write Failing Tests (`RED`)
Fix `UserFactory` in `monolith/apps/users/tests/factories.py` (`password = factory.django.Password("testpass123")`), split `monolith/apps/users/tests/test_views.py` into `monolith/apps/users/tests/test_views/test_register.py` (with `__init__.py`), and create `monolith/apps/users/tests/test_views/test_login.py` (`<= 150` lines). During `RED` (before `uv add djangorestframework-simplejwt`), lazily import `OutstandingToken`, `AccessToken`, and `RefreshToken` inside test bodies after asserting the expected response status code so pytest executes and fails on assertions instead of failing at collection:
- [ ] `test_web_login_success_sets_cookies_and_returns_user`: Returns `200 OK` with exact body `{"id", "email", "username"}` (no tokens in body), sets `access_token` (`Path=/`, `Max-Age=900`) and `refresh_token` (`Path=/api/v1/auth/`, `Max-Age=604800`) cookies with `HttpOnly` and `SameSite=Lax`, decodes `AccessToken` and `RefreshToken` (`token_type`, `user_id == user.id`, `refresh["jti"] == outstanding.jti`), persists `OutstandingToken`, and updates `user.last_login`.
- [ ] `test_web_login_cookie_secure_flag_respects_settings`: Uses `@override_settings(AUTH_COOKIE=...)` to verify `Secure` is set when `SECURE=True` and omitted when `SECURE=False`.
- [ ] `test_mobile_login_success_returns_tokens_and_user_without_cookies`: Returns `200 OK` with exact `{"tokens": {"access", "refresh"}, "user": {"id", "email", "username"}}`, `assert not response.cookies`, decodes `AccessToken` and `RefreshToken` (`token_type`, `user_id == user.id`, `refresh["jti"] == outstanding.jti`), persists `OutstandingToken`, and updates `user.last_login`.
- [ ] `test_login_normalizes_email_to_lowercase`: Parametrized across Web and Mobile login URLs; authenticates `"  User@Example.COM  "` against stored `"user@example.com"` with `200 OK`.
- [ ] `test_login_invalid_credentials_returns_401`: Parametrized across Web/Mobile URLs and invalid scenarios (wrong password, unknown email, `is_active=False`) returning `401 Unauthorized` (`{"detail": "No active account found with the given credentials"}`), asserting no cookies set, no `OutstandingToken` created, and `user.last_login is None`.
- [ ] `test_login_validation_errors_return_400`: Parametrized across Web/Mobile URLs rejecting `{}` payload, invalid email format, and password > 128 chars with `400 Bad Request`.
- [ ] `test_login_ignores_stale_auth_header_and_cookie`: Parametrized across Web/Mobile URLs; invalid `Authorization: Bearer ...` and `access_token` cookie still result in `200 OK`.
- [ ] `test_login_endpoints_in_openapi_schema`: `GET /api/schema/?format=json` returns `200 OK` and includes `post` operations for `/api/v1/auth/login/web/` and `/api/v1/auth/login/mobile/`.

### Step 2: Verify Failure (`VERIFY RED`)
- [ ] Run `uv run --directory monolith pytest apps/users/tests/test_views/test_login.py` and confirm all new login tests fail as expected without collection errors.

### Step 3: Implementation (`GREEN`)
- [ ] Install `djangorestframework-simplejwt` (`uv add --directory monolith djangorestframework-simplejwt`), add `"rest_framework_simplejwt"` and `"rest_framework_simplejwt.token_blacklist"` to `THIRD_PARTY_APPS`, configure `SIMPLE_JWT` and `AUTH_COOKIE` in `monolith/config/settings.py`, and run `uv run --directory monolith python manage.py migrate`.
- [ ] Add `LoginSerializer` (passing `request=self.context.get("request")` to `authenticate` and updating `last_login` when `api_settings.UPDATE_LAST_LOGIN` is enabled), `TokenPairSerializer`, and `MobileLoginResponseSerializer` in `monolith/apps/users/serializers.py`.
- [ ] Create `monolith/apps/users/cookies.py` implementing `set_auth_cookies(response, access_token, refresh_token)` reading lifetimes from `api_settings.ACCESS_TOKEN_LIFETIME` and `api_settings.REFRESH_TOKEN_LIFETIME`.
- [ ] Create `monolith/apps/users/schemas/` (`__init__.py`, `register.py`, `login.py`) with `register_schema`, `web_login_schema` (documenting outgoing `Set-Cookie` headers in `description` and `200` `OpenApiResponse.description`), `mobile_login_schema`, and shared `400`/`401` error definitions.
- [ ] Split `monolith/apps/users/views.py` into `monolith/apps/users/views/` (`__init__.py`, `register.py`, `login.py`) implementing `BaseLoginView` (`get_authenticate_header`), `WebLoginView`, and `MobileLoginView`.
- [ ] Register `login/web/` (`login-web`) and `login/mobile/` (`login-mobile`) in `monolith/apps/users/urls.py`.

### Step 4: Verification & Quality Checks (`REFACTOR & VERIFY`)
- [ ] Lift lazy `OutstandingToken`, `AccessToken`, and `RefreshToken` imports to top-level in `monolith/apps/users/tests/test_views/test_login.py`.
- [ ] Run `uv run --directory monolith pytest` and confirm all tests pass (`GREEN`) with coverage >= 80%.
- [ ] Verify all newly created modules (`cookies.py`, `schemas/*.py`, `views/*.py`) and `tests/test_views/test_login.py` (as well as `serializers.py`) respect the `<= 100–150` line threshold (keeping `tests/test_views/test_register.py` moved as-is without artificial refactoring).
- [ ] Run `uv run --directory monolith python manage.py check` and `uv run --directory monolith python manage.py makemigrations --check --dry-run`.
- [ ] Run `uv run --directory monolith python manage.py spectacular --validate --fail-on-warn` and confirm zero warnings/errors.
- [ ] Run `uv run ruff check . --fix`, `uv run ruff format .`, and `uv run pre-commit run --all-files`.

---

## 3. Acceptance Criteria (Definition of Done)

- [ ] `POST /api/v1/auth/login/web/` and `POST /api/v1/auth/login/mobile/` behave strictly according to [docs/contracts/auth.md](../../contracts/auth.md#2-authentication-login).
- [ ] `djangorestframework-simplejwt` with `token_blacklist` is installed, migrated, and configured via `SIMPLE_JWT` and `AUTH_COOKIE`.
- [ ] Modular package layout (`views/`, `schemas/`, `tests/test_views/`, `cookies.py`, flat `serializers.py`) obeys the `100–150` line threshold for all new modules and `test_login.py` (with `test_register.py` moved intact).
- [ ] `drf-spectacular` generates valid OpenAPI schema for `/register/`, `/login/web/`, and `/login/mobile/` (including outgoing `Set-Cookie` documentation) with zero warnings.
- [ ] Full pytest suite passes with >= 80% coverage.
- [ ] Zero lint or formatting issues from Ruff and `pre-commit`.

---

## 4. Execution Log

- *2026-11-30:* Task specification created and refined after pre-implementation review (`BaseLoginView` 401 header, `UserFactory` password fix, lazy RED token imports, `schemas/` package, `auth.md` 400 contract sync). Ready for TDD Step 1 (`RED`).
