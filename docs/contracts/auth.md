# API Contract: Authentication & Users

- **Contract Version:** 1.0.0
- **Base Route:** `/api/v1/auth/`
- **Supported Authentication Mechanisms:**
  - **Mobile Clients:** Request header `Authorization: Bearer <access_token>`
  - **Web / Desktop Clients:** HttpOnly Cookie `access_token`

---

## 1. User Registration

Single unified endpoint for all client types (Web and Mobile).

* **URL:** `POST /api/v1/auth/register/`
* **Permission:** `AllowAny`
* **Description:** Registers a new user account. Does not issue tokens automatically; the client must perform a subsequent login request.

### Request Body (`application/json`)
```json
{
  "email": "user@example.com",
  "username": "ivan_dev",
  "password": "StrongPassword123!",
  "password_confirm": "StrongPassword123!"
}
```

### Field Validation Rules:
* `email`: Required, valid email format, unique.
* `username`: Required, unique, minimum 5 characters, ASCII characters only (`a-z`, `A-Z`, `0-9`, `@`, `.`, `+`, `-`, `_`).
* `password`: Required, minimum 8 characters, evaluated against Django password validators.
* `password_confirm`: Required, must match `password` exactly (write-only).

### Success Response: `201 Created`
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "ivan_dev"
}
```

### Error Responses:
* **`400 Bad Request`** (Validation failure):
```json
{
  "email": [
    "A user with that email already exists."
  ],
  "password_confirm": [
    "Passwords do not match."
  ]
}
```

---

## 2. Authentication (Login)

### 2.1. Web Login (Cookie-based)
* **URL:** `POST /api/v1/auth/login/web/`
* **Permission:** `AllowAny`
* **Description:** Authenticates web users. Issues JWT tokens stored inside secure, HttpOnly cookies.

#### Request Body (`application/json`)
```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```

#### Success Response: `200 OK`
* **Response Headers (`Set-Cookie`):**
  * `access_token=<JWT_TOKEN>; HttpOnly; Path=/; SameSite=Lax; Max-Age=900; Secure` *(Secure flag active when `DEBUG=False`)*
  * `refresh_token=<JWT_TOKEN>; HttpOnly; Path=/api/v1/auth/; SameSite=Lax; Max-Age=604800; Secure`
* **Response Body (`application/json`):**
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "ivan_dev"
}
```

#### Error Responses:
* **`400 Bad Request`** (Validation failure — missing required fields, malformed email, or password > 128 characters):
```json
{
  "email": [
    "Enter a valid email address."
  ],
  "password": [
    "This field is required."
  ]
}
```
* **`401 Unauthorized`** (Invalid credentials):
```json
{
  "detail": "No active account found with the given credentials"
}
```

---

### 2.2. Mobile Login (Bearer Token / JSON-based)
* **URL:** `POST /api/v1/auth/login/mobile/`
* **Permission:** `AllowAny`
* **Description:** Authenticates mobile clients. Returns JWT tokens directly in the JSON response payload. Does not set cookies.

#### Request Body (`application/json`)
```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```

#### Success Response: `200 OK`
```json
{
  "tokens": {
    "access": "eyJhbGciOi...",
    "refresh": "eyJhbGciOi..."
  },
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "ivan_dev"
  }
}
```

#### Error Responses:
* **`400 Bad Request`** (Validation failure — missing required fields, malformed email, or password > 128 characters):
```json
{
  "email": [
    "Enter a valid email address."
  ],
  "password": [
    "This field is required."
  ]
}
```
* **`401 Unauthorized`** (Invalid credentials):
```json
{
  "detail": "No active account found with the given credentials"
}
```

---

## 3. Token Refresh (Rotation & Blacklist)

Every refresh request enforces token rotation (`ROTATE_REFRESH_TOKENS=True`): the previous refresh token is recorded in the database blacklist (`token_blacklist`), and a new access/refresh pair is issued.

### 3.1. Web Token Refresh
* **URL:** `POST /api/v1/auth/refresh/web/`
* **Permission:** `AllowAny` (Requires valid `refresh_token` cookie)
* **Description:** Extracts `refresh_token` from request cookie, blacklists it, and issues updated `access_token` and `refresh_token` cookies.

#### Request:
* Body: Empty `{}`
* Cookie: `refresh_token=<JWT_TOKEN>`

#### Success Response: `200 OK`
* **Response Headers:** Updated `Set-Cookie` headers for `access_token` and `refresh_token`.
* **Response Body (`application/json`):**
```json
{
  "detail": "Token refreshed successfully"
}
```

#### Error Responses:
* **`401 Unauthorized`** (Missing, expired, or blacklisted token):
```json
{
  "detail": "Token is invalid or expired"
}
```

---

### 3.2. Mobile Token Refresh
* **URL:** `POST /api/v1/auth/refresh/mobile/`
* **Permission:** `AllowAny`
* **Description:** Receives the refresh token in request body, blacklists it, and responds with a fresh token pair.

#### Request Body (`application/json`):
```json
{
  "refresh": "eyJhbGciOi..."
}
```

#### Success Response: `200 OK`
```json
{
  "access": "eyJhbGciOi...",
  "refresh": "eyJhbGciOi..."
}
```

#### Error Responses:
* **`401 Unauthorized`** (Expired or blacklisted token):
```json
{
  "detail": "Token is invalid or expired"
}
```

---

## 4. Logout

### 4.1. Web Logout
* **URL:** `POST /api/v1/auth/logout/web/`
* **Permission:** `AllowAny` / `IsAuthenticated` (Extracts `refresh_token` cookie)
* **Description:** Blacklists the active refresh token in the database and clears client cookies by setting `Max-Age=0`.

#### Request:
* Body: Empty `{}`
* Cookie: `refresh_token=<JWT_TOKEN>`

#### Success Response: `200 OK`
* **Response Headers:** `Set-Cookie` expiration headers (`Max-Age=0`).
* **Response Body (`application/json`):**
```json
{
  "detail": "Successfully logged out"
}
```

---

### 4.2. Mobile Logout
* **URL:** `POST /api/v1/auth/logout/mobile/`
* **Permission:** `IsAuthenticated`
* **Description:** Adds the submitted `refresh` token to the database blacklist.

#### Request Body (`application/json`):
```json
{
  "refresh": "eyJhbGciOi..."
}
```

#### Success Response: `200 OK`
```json
{
  "detail": "Successfully logged out"
}
```

#### Error Responses:
* **`400 Bad Request`** (Missing refresh token):
```json
{
  "refresh": [
    "This field is required."
  ]
}
```
* **`401 Unauthorized`** (Invalid token or missing authentication header):
```json
{
  "detail": "Authentication credentials were not provided."
}
```

---

## 5. Current User Profile (`Me`)

* **URL:** `GET /api/v1/auth/me/`
* **Permission:** `IsAuthenticated`
* **Authentication Fallback Strategy:**
  1. Inspect `Authorization: Bearer <token>` header (Mobile).
  2. Fallback to `access_token` cookie if header is absent (Web).

### Success Response: `200 OK`
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "ivan_dev"
}
```

### Error Responses:
* **`401 Unauthorized`** (Unauthenticated or expired token):
```json
{
  "detail": "Authentication credentials were not provided."
}
```
