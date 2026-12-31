from django.test import override_settings
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization


def test_metrics_endpoint_exposes_django_and_custom_counters(
    db, django_capture_on_commit_callbacks
):
    user = User.objects.create_user(email="m@test.com", password="x")
    org = Organization.objects.create(name="M", slug="m")
    Membership.objects.create(user=user, organization=org, role="member")

    client = APIClient()
    client.force_authenticate(user)
    with django_capture_on_commit_callbacks(execute=True):
        create = client.post(
            f"/api/orgs/{org.id}/tickets/",
            {"title": "Printer jam", "description": "Paper stuck", "priority": "high"},
        )
    assert create.status_code == 201

    res = client.get("/metrics")
    assert res.status_code == 200
    body = res.content.decode()
    assert "django_http_requests_total" in body
    assert 'tickets_created_total{priority="high"}' in body


@override_settings(DEBUG=False, ALLOWED_HOSTS=["localhost"])
def test_metrics_endpoint_allows_cluster_pod_ip_scrape(db):
    res = APIClient().get("/metrics", HTTP_HOST="10.244.0.18:8000")
    assert res.status_code == 200


@override_settings(DEBUG=False, ALLOWED_HOSTS=["localhost"])
def test_normal_api_path_still_rejects_bad_host(db):
    res = APIClient().get("/api/health/", HTTP_HOST="10.244.0.18:8000")
    assert res.status_code == 400
