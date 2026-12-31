from uuid import uuid4

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils.text import slugify
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from rest_framework import serializers

from organizations.models import Membership, Organization

from .models import User


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    company_name = serializers.CharField(max_length=150, write_only=True)

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already registered.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, data):
        user = User.objects.create_user(email=data["email"], password=data["password"])
        name = data["company_name"]
        org = Organization.objects.create(
            name=name, slug=f"{slugify(name)[:40]}-{uuid4().hex[:6]}"
        )
        Membership.objects.create(user=user, organization=org, role=Membership.Role.OWNER)
        return user


class GoogleLoginSerializer(serializers.Serializer):
    credential = serializers.CharField()

    def validate(self, attrs):
        client_id = settings.GOOGLE_OAUTH_CLIENT_ID
        if not client_id:
            raise serializers.ValidationError("Google login is not configured.")
        try:
            claims = id_token.verify_oauth2_token(
                attrs["credential"], google_requests.Request(), client_id
            )
        except ValueError as err:
            raise serializers.ValidationError("Invalid Google token.") from err
        if not claims.get("email_verified") or not claims.get("email"):
            raise serializers.ValidationError("Google email is not verified.")
        attrs["email"] = claims["email"].lower()
        attrs["name"] = claims.get("name", "")
        return attrs