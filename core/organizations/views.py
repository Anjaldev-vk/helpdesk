from django.db import transaction
from rest_framework import generics, permissions

from .models import Membership
from .permissions import IsOrgMember, IsOrgOwner
from .serializers import AcceptInvitationSerializer, InvitationSerializer, MemberSerializer
from .tasks import send_invitation_email


class MemberListView(generics.ListAPIView):
    serializer_class = MemberSerializer
    permission_classes = [permissions.IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        return Membership.objects.filter(
            organization_id=self.kwargs["org_id"]
        ).select_related("user").order_by("id")


class InviteView(generics.CreateAPIView):
    serializer_class = InvitationSerializer
    permission_classes = [permissions.IsAuthenticated, IsOrgOwner]

    def perform_create(self, serializer):
        invite = serializer.save(organization_id=self.kwargs["org_id"])
        # Queue only after the database commit succeeds
        transaction.on_commit(lambda: send_invitation_email.delay(invite.id))


class AcceptInvitationView(generics.CreateAPIView):
    serializer_class = AcceptInvitationSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_scope = "invite_accept"

    def perform_create(self, serializer):
        serializer.save()

    def get_success_headers(self, data):
        return {}