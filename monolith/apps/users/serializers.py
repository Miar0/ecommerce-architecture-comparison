from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()


class UserPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "username")
        read_only_fields = ("id", "email", "username")


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(
        write_only=True,
        max_length=128,
        trim_whitespace=False,
        style={"input_type": "password"},
        help_text="Minimum 8 characters.",
    )
    password_confirm = serializers.CharField(
        write_only=True,
        max_length=128,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    class Meta:
        model = User
        fields = ("email", "username", "password", "password_confirm")
        extra_kwargs = {
            "username": {"trim_whitespace": False},
        }

    def validate_email(self, value: str) -> str:
        normalized_email = value.strip().lower()
        if User.objects.filter(email__iexact=normalized_email).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return normalized_email

    def validate(self, attrs: dict) -> dict:
        errors: dict[str, list[str]] = {}
        password = attrs["password"]
        password_confirm = attrs["password_confirm"]

        if password != password_confirm:
            errors["password_confirm"] = ["Passwords do not match."]

        if not password.strip():
            errors["password"] = ["Password cannot consist solely of whitespace."]
        else:
            user = User(
                email=attrs.get("email", ""),
                username=attrs.get("username", ""),
            )
            try:
                validate_password(password, user=user)
            except DjangoValidationError as exc:
                errors["password"] = list(exc.messages)

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data: dict):
        validated_data.pop("password_confirm")
        return User.objects.create_user(
            email=validated_data["email"],
            username=validated_data["username"],
            password=validated_data["password"],
        )
