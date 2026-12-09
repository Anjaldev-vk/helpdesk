import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from config.asgi import application
from organizations.models import Membership, Organization
from tickets.realtime import notify


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_bad_token_is_rejected():
    communicator = WebsocketCommunicator(application, "/ws/orgs/1/")
    connected, _ = await communicator.connect()
    assert connected
    await communicator.send_json_to({"type": "auth", "token": "garbage"})
    output = await communicator.receive_output()
    assert output["type"] == "websocket.close"
    assert output["code"] == 4401
    await communicator.disconnect()


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_owner_receives_ticket_notification():
    def setup():
        org = Organization.objects.create(name="A", slug="a")
        owner = User.objects.create_user(email="owner@test.com", password="x")
        Membership.objects.create(user=owner, organization=org, role="owner")
        return org.id, str(AccessToken.for_user(owner))

    org_id, token = await sync_to_async(setup)()
    communicator = WebsocketCommunicator(application, f"/ws/orgs/{org_id}/")
    connected, _ = await communicator.connect()
    assert connected
    await communicator.send_json_to({"type": "auth", "token": token})
    assert await communicator.receive_json_from() == {"type": "ready"}

    await sync_to_async(notify)(org_id, 42, "analyzed")
    msg = await communicator.receive_json_from()
    assert msg == {"type": "ticket", "kind": "analyzed", "ticket_id": 42}
    await communicator.disconnect()


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_non_member_is_rejected():
    def setup():
        org_a = Organization.objects.create(name="A", slug="a")
        org_b = Organization.objects.create(name="B", slug="b")
        outsider = User.objects.create_user(email="b@test.com", password="x")
        Membership.objects.create(user=outsider, organization=org_b, role="owner")
        return org_a.id, str(AccessToken.for_user(outsider))

    org_a_id, token = await sync_to_async(setup)()
    communicator = WebsocketCommunicator(application, f"/ws/orgs/{org_a_id}/")
    connected, _ = await communicator.connect()
    assert connected
    await communicator.send_json_to({"type": "auth", "token": token})
    output = await communicator.receive_output()
    assert output["type"] == "websocket.close"
    assert output["code"] == 4401
    await communicator.disconnect()
