import asyncio

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

from organizations.models import Membership


@database_sync_to_async
def find_membership(token, org_id):
    try:
        user_id = int(AccessToken(token)["user_id"])  # checks signature, expiry, type
    except (TokenError, KeyError, ValueError, TypeError):
        return None
    return (
        Membership.objects.filter(user_id=user_id, organization_id=org_id)
        .values("user_id", "role")
        .first()
    )


class OrgConsumer(AsyncJsonWebsocketConsumer):
    timeout_task = None
    joined = ()

    async def connect(self):
        self.org_id = self.scope["url_route"]["kwargs"]["org_id"]
        await self.accept()
        self.timeout_task = asyncio.create_task(self.close_if_silent())

    async def close_if_silent(self):
        await asyncio.sleep(5)
        if not self.joined:
            await self.close(code=4401)

    async def receive_json(self, content):
        if self.joined:
            return
        info = None
        if isinstance(content, dict) and content.get("type") == "auth":
            info = await find_membership(str(content.get("token", "")), self.org_id)
        if info is None:
            await self.close(code=4401)
            return

        groups = [f"org-{self.org_id}-user-{info['user_id']}"]
        if info["role"] in ("owner", "agent"):
            groups.append(f"org-{self.org_id}-staff")
        for group in groups:
            await self.channel_layer.group_add(group, self.channel_name)
        self.joined = groups
        await self.send_json({"type": "ready"})

    async def disconnect(self, code):
        if self.timeout_task:
            self.timeout_task.cancel()
        for group in self.joined:
            await self.channel_layer.group_discard(group, self.channel_name)

    async def ticket_event(self, event):
        await self.send_json(
            {"type": "ticket", "kind": event["kind"], "ticket_id": event["ticket_id"]}
        )
