# TASK-01.1: Argon2 Password Hashing Configuration

- **Epic:** [EPIC-01: Authentication & User Management](../epics/EPIC-01-auth-and-users.md)
- **Status:** Active
- **Component:** Django Monolith (`monolith/config/settings.py`, `monolith/apps/users/tests/test_models.py`)
- **Methodology:** Strict TDD (Tests First -> Implementation -> Verification)

---

## 1. Objective & Context

Upgrade the default Django password hashing mechanism from `PBKDF2` to **`Argon2`** (`Argon2PasswordHasher`), the winner of the Password Hashing Competition recommended by OWASP for modern web applications. Maintain `PBKDF2PasswordHasher` as a fallback to support legacy/existing password hashes.

---

## 2. Strict TDD Execution Plan

> [!IMPORTANT]
> **Strict TDD Rule:** Step 1 (writing tests) and Step 2 (confirming test failure) **must** be executed before modifying `settings.py` or installing `argon2-cffi`.

### Step 1: Write Failing Tests (`RED`)
Add the following test cases to `monolith/apps/users/tests/test_models.py`:
- [ ] `test_argon2_is_primary_password_hasher`: Assert that `settings.PASSWORD_HASHERS[0]` is `"django.contrib.auth.hashers.Argon2PasswordHasher"`.
- [ ] `test_user_password_hashed_with_argon2`: Create a user via `User.objects.create_user(...)` and assert that `user.password.startswith("argon2$")` and `user.check_password(raw_password)` returns `True`.
- [ ] `test_pbkdf2_fallback_verification`: Create a password hash explicitly using `PBKDF2PasswordHasher` (`make_password(raw_password, hasher="pbkdf2_sha256")`), assign it to a user, and assert `user.check_password(raw_password)` returns `True`.

### Step 2: Verify Failure (`VERIFY RED`)
- [ ] Run `uv run --directory monolith pytest apps/users/tests/test_models.py` and confirm the new Argon2 tests fail as expected.

### Step 3: Implementation (`GREEN`)
- [ ] Add `argon2-cffi` dependency to `monolith/pyproject.toml` (`uv add --directory monolith argon2-cffi`).
- [ ] Configure `PASSWORD_HASHERS` in `monolith/config/settings.py`:
  ```python
  PASSWORD_HASHERS = [
      "django.contrib.auth.hashers.Argon2PasswordHasher",
      "django.contrib.auth.hashers.PBKDF2PasswordHasher",
      "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
      "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
      "django.contrib.auth.hashers.ScryptPasswordHasher",
  ]
  ```

### Step 4: Verification & Quality Checks (`REFACTOR & VERIFY`)
- [ ] Re-run `uv run --directory monolith pytest apps/users/tests/test_models.py` and confirm all tests pass (`GREEN`) with coverage >= 80%.
- [ ] Run `uv run ruff check . --fix` and `uv run ruff format .`.

---

## 3. Acceptance Criteria (Definition of Done)

- [ ] `argon2-cffi` is installed and locked in `monolith/pyproject.toml` and `monolith/uv.lock`.
- [ ] `Argon2PasswordHasher` is configured as the primary password hasher in `monolith/config/settings.py`.
- [ ] All unit tests in `monolith/apps/users/tests/test_models.py` pass.
- [ ] Zero lint or formatting issues from Ruff.

---

## 4. Execution Log

- *2026-11-02:* Task specification created. Ready for TDD Step 1 (`RED`).
