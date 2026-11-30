import pytest
from django.contrib.auth import get_user_model

from apps.users.tests.factories import UserFactory

User = get_user_model()
REGISTER_URL = "/api/v1/auth/register/"


@pytest.fixture
def valid_register_payload():
    return {
        "email": "user@example.com",
        "username": "danko_dev",
        "password": "StrongPassword123!",
        "password_confirm": "StrongPassword123!",
    }


@pytest.mark.django_db
class TestRegisterView:
    def test_register_success(self, api_client, valid_register_payload):
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 201
        assert not response.cookies
        assert set(response.data.keys()) == {"id", "email", "username"}

        user = User.objects.get(id=response.data["id"])
        assert response.data == {
            "id": user.id,
            "email": "user@example.com",
            "username": "danko_dev",
        }
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
        assert user.password.startswith("argon2$")
        assert user.check_password("StrongPassword123!") is True

    def test_register_normalizes_email_to_lowercase(
        self, api_client, valid_register_payload
    ):
        valid_register_payload["email"] = "  User.Test@Example.COM  "
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 201
        assert response.data["email"] == "user.test@example.com"
        assert User.objects.get(id=response.data["id"]).email == "user.test@example.com"

    def test_register_duplicate_email_case_insensitive_returns_400(
        self, api_client, valid_register_payload
    ):
        UserFactory(email="user@example.com")
        valid_register_payload.update(
            {"email": "USER@Example.COM", "username": "other_user"}
        )
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert response.data["email"] == ["A user with that email already exists."]

    def test_register_duplicate_username_returns_400(
        self, api_client, valid_register_payload
    ):
        UserFactory(username="danko_dev")
        valid_register_payload["email"] = "other@example.com"
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert response.data["username"] == [
            "A user with that username already exists."
        ]

    def test_register_password_mismatch_returns_400(
        self, api_client, valid_register_payload
    ):
        valid_register_payload["password_confirm"] = "DifferentPassword123!"
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert response.data["password_confirm"] == ["Passwords do not match."]
        assert User.objects.count() == 0

    @pytest.mark.parametrize(
        "weak_password",
        ["Short1!", "12345678", "password123", "danko_dev123!", "        ", "A" * 129],
    )
    def test_register_weak_passwords_rejected(
        self, api_client, valid_register_payload, weak_password
    ):
        valid_register_payload.update(
            {"password": weak_password, "password_confirm": weak_password}
        )
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert "password" in response.data
        assert User.objects.count() == 0

    @pytest.mark.parametrize(
        "invalid_username",
        ["abcd", "usrюзернейм", "invalid space", "user@name!", "  danko_dev  "],
    )
    def test_register_invalid_username_rejected(
        self, api_client, valid_register_payload, invalid_username
    ):
        valid_register_payload["username"] = invalid_username
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert "username" in response.data

    def test_register_invalid_email_format_returns_400(
        self, api_client, valid_register_payload
    ):
        valid_register_payload["email"] = "not-an-email"
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 400
        assert "email" in response.data

    def test_register_missing_required_fields_returns_400(self, api_client):
        response = api_client.post(REGISTER_URL, {}, format="json")

        assert response.status_code == 400
        assert {"email", "username", "password", "password_confirm"}.issubset(
            response.data.keys()
        )

    def test_register_ignores_privilege_escalation_fields(
        self, api_client, valid_register_payload
    ):
        payload = {
            **valid_register_payload,
            "is_staff": True,
            "is_superuser": True,
            "is_active": False,
        }
        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == 201
        user = User.objects.get(id=response.data["id"])
        assert user.is_staff is False
        assert user.is_superuser is False
        assert user.is_active is True

    def test_register_ignores_invalid_auth_header_and_cookie(
        self, api_client, valid_register_payload
    ):
        api_client.credentials(HTTP_AUTHORIZATION="Bearer invalid-token")
        api_client.cookies["access_token"] = "stale-cookie-token"
        response = api_client.post(REGISTER_URL, valid_register_payload, format="json")

        assert response.status_code == 201

    def test_register_endpoint_in_openapi_schema(self, api_client):
        response = api_client.get("/api/schema/", {"format": "json"})

        assert response.status_code == 200
        schema = response.json()
        assert "/api/v1/auth/register/" in schema["paths"]
        assert "post" in schema["paths"]["/api/v1/auth/register/"]
