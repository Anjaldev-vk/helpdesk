import pytest
from rest_framework.test import APIClient

DATA = {"email": "a@test.com", "password": "Str0ng-Pass-2026", "company_name": "Acme"}


@pytest.mark.django_db
def test_register_login_and_me():
    client = APIClient()
    assert client.post("/api/auth/register/", DATA).status_code == 201

    login = client.post(
        "/api/auth/login/", {"email": DATA["email"], "password": DATA["password"]}
    )
    assert login.status_code == 200

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    me = client.get("/api/auth/me/")
    assert me.data["id"]
    assert me.data["organizations"][0]["membership_id"]
    assert me.data["organizations"][0]["role"] == "owner"


@pytest.mark.django_db
def test_me_requires_login():
    assert APIClient().get("/api/auth/me/").status_code == 401


@pytest.mark.django_db
def test_duplicate_email_is_rejected():
    client = APIClient()
    client.post("/api/auth/register/", DATA)
    assert client.post("/api/auth/register/", DATA).status_code == 400


@pytest.mark.django_db
def test_mixed_case_login_succeeds():
    client = APIClient()
    assert client.post("/api/auth/register/", DATA).status_code == 201

    login = client.post(
        "/api/auth/login/", {"email": "A@Test.Com", "password": DATA["password"]}
    )
    assert login.status_code == 200
    assert "access" in login.data