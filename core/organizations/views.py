from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership, Team
from .permissions import IsOrgMember, IsOrgOwner
from .serializers import (
    AcceptInvitationSerializer,
    InvitationSerializer,
    MemberSerializer,
    TeamMembersSerializer,
    TeamSerializer,
    TeamStaffSerializer,
)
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


class TeamBase:
    """Anyone in the company can read teams; only owners can change them."""

    def get_permissions(self):
        writing = self.request.method not in permissions.SAFE_METHODS
        return [permissions.IsAuthenticated(), (IsOrgOwner if writing else IsOrgMember)()]

    def get_queryset(self):
        return (
            Team.objects.filter(organization_id=self.kwargs["org_id"])
            .prefetch_related("members")
            .order_by("name")
        )

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False):
            return TeamStaffSerializer
        role = (
            Membership.objects.filter(
                user=self.request.user, organization_id=self.kwargs["org_id"]
            )
            .values_list("role", flat=True)
            .first()
        )
        # Employees see team names; who is in each team is staff business
        return TeamSerializer if role == Membership.Role.MEMBER else TeamStaffSerializer


class TeamListCreateView(TeamBase, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        try:
            serializer.save(organization_id=self.kwargs["org_id"])
        except IntegrityError as err:
            raise ValidationError({"name": ["A team with this name already exists."]}) from err


class TeamDetailView(TeamBase, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]


class TeamMembersView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOrgOwner]

    def put(self, request, org_id, pk):
        team = get_object_or_404(Team, pk=pk, organization_id=org_id)
        serializer = TeamMembersSerializer(data=request.data, context={"org_id": org_id})
        serializer.is_valid(raise_exception=True)
        team.members.set(serializer.validated_data["membership_ids"])
        return Response({
            "id": team.id,
            "name": team.name,
            "members": sorted(m.id for m in team.members.all()),
        })