from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegisterSerializer, UserPublicSerializer


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Register a new user account",
        description=(
            "Unified public registration endpoint for Web and Mobile clients. "
            "Creates a standard active user account without issuing JWT tokens."
        ),
        request=RegisterSerializer,
        examples=[
            OpenApiExample(
                "Valid Registration",
                value={
                    "email": "user@example.com",
                    "username": "danko_dev",
                    "password": "StrongPassword123!",
                    "password_confirm": "StrongPassword123!",
                },
                request_only=True,
            ),
        ],
        responses={
            201: OpenApiResponse(
                response=UserPublicSerializer,
                description="User registered successfully.",
            ),
            400: OpenApiResponse(
                response=inline_serializer(
                    name="RegisterValidationError",
                    fields={
                        "email": serializers.ListField(
                            child=serializers.CharField(),
                            required=False,
                        ),
                        "username": serializers.ListField(
                            child=serializers.CharField(),
                            required=False,
                        ),
                        "password": serializers.ListField(
                            child=serializers.CharField(),
                            required=False,
                        ),
                        "password_confirm": serializers.ListField(
                            child=serializers.CharField(),
                            required=False,
                        ),
                    },
                ),
                description="Validation error.",
                examples=[
                    OpenApiExample(
                        "Validation Error",
                        value={
                            "email": ["A user with that email already exists."],
                            "username": ["A user with that username already exists."],
                            "password": [
                                "This password is too short. It must contain at least 8 characters."
                            ],
                            "password_confirm": ["Passwords do not match."],
                        },
                        response_only=True,
                        status_codes=["400"],
                    ),
                ],
            ),
        },
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserPublicSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )
