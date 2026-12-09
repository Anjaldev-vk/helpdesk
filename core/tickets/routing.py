from django.urls import path

from .consumers import OrgConsumer

websocket_urlpatterns = [path("ws/orgs/<int:org_id>/", OrgConsumer.as_asgi())]
