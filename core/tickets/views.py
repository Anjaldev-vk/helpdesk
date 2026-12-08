from datetime import timedelta

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.pagination import PageNumberPagination

from organizations.models import Membership
from organizations.permissions import IsOrgMember

from .filters import TicketFilter
from .models import Ticket
from .serializers import CommentSerializer, TicketSerializer, TicketUpdateSerializer


RESPONSE_TIME = {
    "high": timedelta(hours=4),
    "medium": timedelta(hours=24),
    "low": timedelta(hours=72),
}


class TicketPagination(PageNumberPagination):
    page_size = 20


class TicketAccessMixin:
    permission_classes = [permissions.IsAuthenticated, IsOrgMember]

    def get_membership(self):
        return Membership.objects.get(
            user=self.request.user, organization_id=self.kwargs["org_id"]
        )

    def get_queryset(self):
        membership = self.get_membership()
        tickets = Ticket.objects.filter(organization_id=self.kwargs["org_id"])

        if membership.role == Membership.Role.OWNER:
            return tickets

        mine = Q(created_by=self.request.user)

        if membership.role == Membership.Role.AGENT:
            # Own, team, unassigned-team and assigned tickets
            return tickets.filter(
                mine
                | Q(team__in=membership.teams.all())
                | Q(team=None)
                | Q(assignee=membership)
            )

        return tickets.filter(mine)


class TicketListCreateView(TicketAccessMixin, generics.ListCreateAPIView):
    serializer_class = TicketSerializer
    pagination_class = TicketPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TicketFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "priority"]

    def perform_create(self, serializer):
        priority = serializer.validated_data.get("priority", Ticket.Priority.MEDIUM)
        serializer.save(
            organization_id=self.kwargs["org_id"],
            created_by=self.request.user,
            due_at=timezone.now() + RESPONSE_TIME[priority],
        )


class TicketDetailView(TicketAccessMixin, generics.RetrieveUpdateAPIView):
    http_method_names = ["get", "patch"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return TicketUpdateSerializer
        return TicketSerializer

    def perform_update(self, serializer):
        if self.get_membership().role == Membership.Role.MEMBER:
            raise PermissionDenied("Only agents and owners can update tickets.")
        serializer.save()


class CommentListCreateView(TicketAccessMixin, generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_ticket(self):
        # super() applies the ticket access rules above
        return get_object_or_404(super().get_queryset(), pk=self.kwargs["ticket_id"])

    def get_queryset(self):
        comments = self.get_ticket().comments.all()
        if self.get_membership().role == Membership.Role.MEMBER:
            return comments.filter(is_internal=False)
        return comments

    def perform_create(self, serializer):
        ticket = self.get_ticket()
        is_member = self.get_membership().role == Membership.Role.MEMBER
        if is_member and serializer.validated_data.get("is_internal"):
            raise PermissionDenied("Members cannot write internal notes.")
        serializer.save(ticket=ticket, author=self.request.user)