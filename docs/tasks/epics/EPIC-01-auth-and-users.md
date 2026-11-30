# EPIC-01: Authentication & User Management (Django Monolith)

- **Status:** Planned
- **Component:** Django Monolith (`monolith/apps/users`)
- **API Contract:** [docs/contracts/auth.md](../../contracts/auth.md)
- **Methodology:** Strict TDD (Test-Driven Development) & OpenAPI Synchronization

---

## 1. Overview & Business Context

The objective of this Epic is to establish a secure, production-grade authentication and user management domain for the Django monolithic implementation within the e-commerce architecture comparison platform.

The system caters to two distinct client architectures:
1. **Web / Desktop Clients:** Token exchange secured via `HttpOnly`, `SameSite=Lax` cookies to prevent XSS-based credential extraction.
2. **Mobile Clients:** Standard REST paradigm with JSON payloads returning JWT tokens, authorized via standard `Authorization: Bearer <token>` headers.

---

## 2. Scope & Functional Requirements

### 2.1. Password Hashing (`Argon2`)
- Configure `Argon2PasswordHasher` (`argon2-cffi`) as the primary password hashing algorithm in `PASSWORD_HASHERS`, maintaining `PBKDF2PasswordHasher` as a fallback.
- Ensure all newly created user accounts store passwords hashed with the `argon2$` prefix.

### 2.2. Registration (`POST /api/v1/auth/register/`)
- Public endpoint for creating user accounts.
- Enforces uniqueness on `email` and `username`.
- Validates password complexity via Django's password validators and verifies `password` == `password_confirm`.
- Returns `201 Created` with public fields (`id`, `email`, `username`). Does not issue tokens automatically.

### 2.3. Login Authentication
- **Web Login:** `POST /api/v1/auth/login/web/` — Authenticates credentials (`email`, `password`), generates JWT access/refresh pair, and sets them as `HttpOnly` cookies using `settings.AUTH_COOKIE`.
- **Mobile Login:** `POST /api/v1/auth/login/mobile/` — Authenticates credentials (`email`, `password`), returns tokens and user object in the JSON body.

### 2.4. Token Refresh with Rotation & Blacklisting
- Enforces strict token rotation (`ROTATE_REFRESH_TOKENS = True`): every refresh request registers the old refresh token into the database blacklist (`rest_framework_simplejwt.token_blacklist`) and issues a new pair.
- **Web Refresh:** `POST /api/v1/auth/refresh/web/` — Reads refresh cookie and sets refreshed cookies.
- **Mobile Refresh:** `POST /api/v1/auth/refresh/mobile/` — Consumes refresh token from JSON body, responds with renewed JSON tokens.

### 2.5. Dual Authentication Backend (`DualJWTAuthentication`) & User Profile (`GET /api/v1/auth/me/`)
- Custom authentication class residing in `monolith/apps/users/authentication.py` and configured in `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]`.
- **Priority Fallback Logic:**
  1. Inspects `Authorization: Bearer <token>` header (Mobile requests).
  2. If absent, inspects `access_token` cookie (Web requests).
  3. Returns `None` if no token is found (allowing anonymous/public handling).
  4. Raises `AuthenticationFailed` (401) on invalid/expired tokens.
- **User Profile (`GET /api/v1/auth/me/`):** Protected endpoint (`IsAuthenticated`) returning authenticated user attributes (`id`, `email`, `username`).

### 2.6. Logout
- Revokes active refresh tokens by persisting them to the database blacklist table (`OutstandingToken` / `BlacklistedToken`).
- **Web Logout:** `POST /api/v1/auth/logout/web/` — Clears client-side cookies (`Max-Age=0`) and blacklists refresh token.
- **Mobile Logout:** `POST /api/v1/auth/logout/mobile/` — Requires `IsAuthenticated`, adds submitted refresh token to blacklist.

---

## 3. Code Architecture & Maintainability Guidelines

To guarantee maintainability, high readability, and clean code hygiene as the codebase scales, the following file and structural rules are strictly enforced:

### 3.1. Start Flat, Split on Growth (Layered Architecture)
Start with clean, flat layered files (`views.py`, `serializers.py`, `tests/test_models.py`, `tests/test_serializers.py`, `tests/test_views.py`). Do **not** create nested sub-packages prematurely for small, single-feature modules:
```text
# Initial flat layered layout (when files are <= 100–150 lines)
monolith/apps/users/
├── tests/
│   ├── test_models.py
│   ├── test_serializers.py   # Optional when serializer logic needs dedicated unit tests
│   └── test_views.py
├── models.py
├── serializers.py
├── views.py
├── authentication.py         # DualJWTAuthentication
└── urls.py
```

When any module (`views.py`, `serializers.py`, or a layered test file such as `tests/test_views.py`) exceeds the growth threshold, convert it into a package split by logical feature:
```text
# Scaled modular package layout (after exceeding ~100–150 lines)
monolith/apps/users/
├── views/
│   ├── __init__.py       # Exposes views cleanly for urls.py
│   ├── register.py       # RegisterView
│   ├── login.py          # WebLoginView, MobileLoginView
│   ├── tokens.py         # WebRefreshView, MobileRefreshView, WebLogoutView, MobileLogoutView
│   └── profile.py        # MeView
├── serializers/
│   ├── __init__.py
│   ├── auth.py           # Register, Login, Refresh, and Logout serializers
│   └── user.py           # UserPublicSerializer
├── tests/
│   ├── test_models.py
│   └── test_views/       # Split from test_views.py once > 100–150 lines
│       ├── __init__.py
│       ├── test_register.py
│       ├── test_login.py
│       ├── test_refresh.py
│       ├── test_profile.py
│       └── test_logout.py
├── authentication.py     # DualJWTAuthentication
└── urls.py
```

### 3.2. File Growth & Splitting Threshold
- If any individual file (`views.py`, `serializers.py`, `tests/test_views.py`, etc.) exceeds **100–150 lines** or becomes cluttered with multiple distinct responsibilities, it must be converted into a package and subdivided into focused, single-purpose files.
- Each sub-module or test file should focus strictly on one logical area (e.g. Registration vs Login vs Tokens).

### 3.3. OpenAPI (`drf-spectacular`) Schema Isolation
- Standard OpenAPI metadata is decorated via `@extend_schema` directly above the view class/methods.
- **De-clutter Rule:** If documentation metadata (e.g. detailed cookie parameter definitions, custom response examples, complex error payloads) causes significant visual noise in a view file, the schemas must be extracted into `apps/users/schemas.py` (or a modular `apps/users/schemas/` package as endpoints grow) to keep the core view logic clean and readable.

---

## 4. OpenAPI Documentation with `drf-spectacular`

To ensure OpenAPI/Swagger UI matches runtime responses and the API contract identically, every endpoint must strictly adhere to the following schema documentation rules as part of each subtask's Definition of Done:

1. **`@extend_schema` Decorator:**
   - Explicit `tags=["Authentication"]` or `tags=["Users"]`.
   - Clear `summary` and `description`.
   - Explicit `request` serializer (or custom inline serializer).
   - Explicit `responses`: mapping HTTP status codes (`200`, `201`, `400`, `401`) to exact serializer schemas or standard error serializers.
2. **Cookie Parameter Documentation:**
   - Endpoints consuming request cookies (`/refresh/web/`, `/logout/web/`) must document incoming cookies via `OpenApiParameter(location=OpenApiParameter.COOKIE)`.
   - Endpoints issuing or clearing cookies (`/login/web/`, `/refresh/web/`, `/logout/web/`) must document outgoing `Set-Cookie` headers and attributes (`HttpOnly`, `SameSite=Lax`, `Path`, `Max-Age`, `Secure`) in the endpoint `description` and `200` `OpenApiResponse.description`.
3. **Automated Schema Verification:**
   - The test suite and pre-commit must validate OpenAPI schema generation using:
     ```bash
     python manage.py spectacular --validate --fail-on-warn
     ```

---

## 5. Development Methodology: Strict TDD

All implementation tasks follow a strict Test-Driven Development workflow:

```mermaid
flowchart LR
    A["1. API Contract & Task Spec"] --> B["2. Write Tests (RED)"]
    B --> C["3. Implement Code (GREEN)"]
    C --> D["4. Refactor & OpenAPI Schema"]
    D --> E["5. Coverage & Lint Check"]
```

### Testing Coverage Requirements:
* **Happy Paths:** Password hashing with Argon2, Registration, Web/Mobile Login, Web/Mobile Refresh, Web/Mobile Logout, Profile `/me/`.
* **Validation & Edge Cases:** Malformed email, duplicate email/username, password mismatch, short passwords, invalid characters in username.
* **Security & Rotation:** Expired tokens, tampered signatures, replaying blacklisted tokens, cookie security attributes (`HttpOnly`, `SameSite=Lax`, `Secure`).
* **Dual Auth:** Ensuring `/me/` succeeds both via Bearer Header and via Cookie independently.
* **Code Coverage:** Minimum 80% coverage on `apps/users` as enforced by `pytest --cov`.

---

## 6. Subtasks Breakdown

Detailed task specifications are created sequentially in `docs/tasks/active/TASK-01.x-<slug>.md` prior to starting each task:

- [x] **TASK-01.1: Argon2 Password Hashing Configuration**
  - Add `argon2-cffi` dependency, configure `PASSWORD_HASHERS` with `Argon2PasswordHasher` as primary and `PBKDF2PasswordHasher` as fallback, and verify with unit tests in `test_models.py`.
- [x] **TASK-01.2: User Registration Endpoint (`POST /api/v1/auth/register/`)**
  - Implement `RegisterSerializer`, `UserPublicSerializer`, `RegisterView`, OpenAPI `@extend_schema`, and full TDD test suite (`tests/test_views.py`).
- [ ] **TASK-01.3: Web & Mobile Login Endpoints (`POST /api/v1/auth/login/web/` & `/mobile/`)**
  - Implement `WebLoginView` (setting `HttpOnly` cookies via `settings.AUTH_COOKIE`) and `MobileLoginView` (returning JSON tokens + user data), OpenAPI schemas, and TDD tests (splitting `views.py` / `tests/test_views.py` into packages once files exceed ~100–150 lines).
- [ ] **TASK-01.4: Token Refresh with Rotation & DB Blacklist (`POST /api/v1/auth/refresh/web/` & `/mobile/`)**
  - Implement `WebRefreshView` and `MobileRefreshView` with token rotation and `token_blacklist` persistence, OpenAPI schemas, and TDD tests (`tests/test_views/test_refresh.py`).
- [ ] **TASK-01.5: DualJWTAuthentication & Current User Profile (`GET /api/v1/auth/me/`)**
  - Implement `DualJWTAuthentication` (Header priority -> Cookie fallback), register in `REST_FRAMEWORK`, implement `MeView`, OpenAPI schema, and TDD tests (`tests/test_views/test_profile.py` + `tests/test_authentication.py` as needed).
- [ ] **TASK-01.6: Web & Mobile Logout Endpoints (`POST /api/v1/auth/logout/web/` & `/mobile/`)**
  - Implement `WebLogoutView` (cookie deletion + token blacklisting) and `MobileLogoutView` (authenticated token blacklisting), OpenAPI schemas, and TDD tests (`tests/test_views/test_logout.py`).

---

## 7. Acceptance Criteria

- [x] Passwords are hashed using `Argon2PasswordHasher` by default.
- [ ] All endpoints implemented according to the [API Contract](../../contracts/auth.md).
- [ ] Code follows the layered start-flat, split-on-growth architecture (`views.py`/`views/`, `serializers.py`/`serializers/`, `tests/test_views.py`/`tests/test_views/`) without overgrown files.
- [x] User registration creates users with validated fields and passwords.
- [ ] Web login and refresh issue secure `HttpOnly` cookies configured via `settings.AUTH_COOKIE`.
- [ ] Mobile login and refresh return tokens in JSON payloads.
- [ ] Token refresh enforces database rotation; reused tokens produce `401 Unauthorized`.
- [ ] Logout invalidates tokens in `token_blacklist` and flushes cookies for web.
- [ ] `DualJWTAuthentication` correctly authenticates both Headers and Cookies.
- [ ] All endpoints are fully documented via `drf-spectacular` without schema warnings.
- [ ] Test coverage exceeds 80% via `pytest`.
- [ ] `ruff check .` and pre-commit hooks pass cleanly.
