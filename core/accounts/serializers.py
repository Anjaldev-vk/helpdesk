from uuid import uuid4

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils.text import slugify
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