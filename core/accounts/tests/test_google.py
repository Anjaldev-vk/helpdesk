from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient

User = get_user_model()
URL = "/api/auth/google/"
PATCH_TARGET = "accounts.serializers.id_token.verify_oauth2_token"


@pytest.fixture
def client():
    return APIClient()


@override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client-id.apps.googleusercontent.com")
def test_google_login_creates_new_user_and_returns_tokens(db, client):
    claims = {"email": "NewUser@Gmail.com", "email_verified": True, "name": "New User"}
    with patch(PATCH_TARGET, return_value=claims) as mock_verify:
        res = client.post(URL, {"credential": "fake-id-token"})

    assert res.status_code == 200
    assert "access" in res.data and "refresh" in res.data
    mock_verify.assert_called_once()

    user = User.objects.get(email="newuser@gmail.com")
    assert not user.has_usable_password()

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    me = client.get("/api/auth/me/")
    assert me.status_code == 200
    assert me.data["id"] == user.id


@override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client-id.apps.googleusercontent.com")
def test_google_login_reuses_existing_user_without_duplicate(db, client):
    existing = User.objects.create_user(email="alice@example.com", password="Str0ng-Password!")
    claims = {"email": "Alice@Example.com", "email_verified": True, "name": "Alice"}

    with patch(PATCH_TARGET, return_value=claims):
        res = client.post(URL, {"credential": "fake-id-token"})

    assert res.status_code == 200
    assert "access" in res.data and "refresh" in res.data
    assert User.objects.filter(email__iexact="alice@example.com").count() == 1
    assert existing.has_usable_password()

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    me = client.get("/api/auth/me/")
    assert me.status_code == 200
    assert me.data["id"] == existing.id


@override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client-id.apps.googleusercontent.com")
def test_google_login_rejects_unverified_email(db, client):
    claims = {"email": "victim@example.com", "email_verified": False}
    with patch(PATCH_TARGET, return_value=claims):
        res = client.post(URL, {"credential": "fake-id-token"})

    assert res.status_code == 400
    assert not User.objects.filter(email="victim@example.com").exists()


@override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client-id.apps.googleusercontent.com")
def test_google_login_rejects_invalid_token(db, client):
    with patch(PATCH_TARGET, side_effect=ValueError("Invalid token")):
        res = client.post(URL, {"credential": "bad-token"})

    assert res.status_code == 400
    assert User.objects.count() == 0


@override_settings(GOOGLE_OAUTH_CLIENT_ID="")
def test_google_login_returns_400_when_unconfigured(db, client):
    with patch(PATCH_TARGET) as mock_verify:
        res = client.post(URL, {"credential": "any-token"})

    assert res.status_code == 400
    mock_verify.assert_not_called()
