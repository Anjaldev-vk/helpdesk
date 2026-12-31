import uuid
from datetime import timedelta
from pathlib import Path

from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from events.outbox import record_event
from organizations.models import Membership
from organizations.permissions import IsOrgMember, IsOrgOwner

from . import storage
from .filters import TicketFilter
from .metrics import tickets_created_total
from .models import Attachment, Ticket
from .realtime import notify
from .serializers import (
    MAX_SIZE,
    AttachmentCreateSerializer,
    CommentSerializer,
    TicketAgentSerializer,
    TicketSerializer,
    TicketUpdateSerializer,
)

RESPONSE_TIME = {
    "high": timedelta(hours=4),
    "medium": timedelta(hours=24),
    "low": timedelta(hours=72),
}


def serializer_for(role):
    return TicketSerializer if role == Membership.Role.MEMBER else TicketAgentSerializer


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
    pagination_class = TicketPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TicketFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "priority"]

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False):  # API docs generation
            return TicketAgentSerializer
        return serializer_for(self.get_membership().role)

    @transaction.atomic
    def perform_create(self, serializer):
        org_id = self.kwargs["org_id"]
        priority = serializer.validated_data.get("priority", Ticket.Priority.MEDIUM)
        ticket = serializer.save(
            organization_id=org_id,
            created_by=self.request.user,
            due_at=timezone.now() + RESPONSE_TIME[priority],
        )
        record_event("ticket.created", ticket.id, {
            "ticket_id": ticket.id,
            "org_id": org_id,
            "title": ticket.title,
            "description": ticket.description,
        })
        transaction.on_commit(lambda: notify(org_id, ticket.id, "created"))
        transaction.on_commit(lambda: cache.delete(stats_key(org_id)))
        transaction.on_commit(lambda: tickets_created_total.labels(priority=priority).inc())


class TicketDetailView(TicketAccessMixin, generics.RetrieveUpdateAPIView):
    http_method_names = ["get", "patch"]

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False):
            return TicketAgentSerializer
        if self.request.method == "PATCH":
            return TicketUpdateSerializer
        return serializer_for(self.get_membership().role)

    def perform_update(self, serializer):
        if self.get_membership().role == Membership.Role.MEMBER:
            raise PermissionDenied("Only agents and owners can update tickets.")
        ticket = serializer.save()
        transaction.on_commit(
            lambda: notify(
                ticket.organization_id, ticket.id, "updated", user_id=ticket.created_by_id
            )
        )
        transaction.on_commit(lambda: cache.delete(stats_key(self.kwargs["org_id"])))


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
        comment = serializer.save(ticket=ticket, author=self.request.user)
        # Internal notes notify staff only
        creator = None if comment.is_internal else ticket.created_by_id
        transaction.on_commit(
            lambda: notify(ticket.organization_id, ticket.id, "comment", user_id=creator)
        )


def stats_key(org_id):
    return f"stats:{org_id}"


class TicketStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOrgOwner]

    def get(self, request, org_id):
        data = cache.get(stats_key(org_id))
        if data is None:
            rows = (
                Ticket.objects.filter(organization_id=org_id)
                .values("status")
                .annotate(n=Count("id"))
            )
            data = {status: 0 for status in Ticket.Status.values}
            data.update({row["status"]: row["n"] for row in rows})
            cache.set(stats_key(org_id), data, timeout=60)
        return Response(data)


class AttachmentListCreateView(TicketAccessMixin, APIView):
    def get_ticket(self):
        # Same access rules as tickets: members only reach their own
        return get_object_or_404(self.get_queryset(), pk=self.kwargs["ticket_id"])

    def get(self, request, org_id, ticket_id):
        items = self.get_ticket().attachments.filter(status=Attachment.Status.UPLOADED)
        return Response([
            {
                "id": a.id,
                "filename": a.filename,
                "content_type": a.content_type,
                "size": a.size,
                "url": storage.presigned_download(a.key, a.filename),
            }
            for a in items
        ])

    def post(self, request, org_id, ticket_id):
        ticket = self.get_ticket()
        if ticket.attachments.count() >= 10:
            raise ValidationError("A ticket can have at most 10 attachments.")
        serializer = AttachmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # The key is generated by us; never build it from the user's filename
        key = f"orgs/{org_id}/tickets/{ticket.id}/{uuid.uuid4().hex}"
        attachment = Attachment.objects.create(
            ticket=ticket,
            uploaded_by=request.user,
            filename=Path(data["filename"]).name[:255],
            content_type=data["content_type"],
            size=data["size"],
            key=key,
        )
        return Response({
            "id": attachment.id,
            "upload_url": storage.presigned_upload(key, data["content_type"]),
            "headers": {"Content-Type": data["content_type"]},
        }, status=201)


class AttachmentConfirmView(TicketAccessMixin, APIView):
    def post(self, request, org_id, ticket_id, pk):
        ticket = get_object_or_404(self.get_queryset(), pk=ticket_id)
        attachment = get_object_or_404(ticket.attachments, pk=pk, uploaded_by=request.user)

        if attachment.status != Attachment.Status.UPLOADED:
            size = storage.object_size(attachment.key)
            if size is None:
                raise ValidationError("The file was not uploaded.")
            if size != attachment.size or size > MAX_SIZE:
                storage.delete_object(attachment.key)
                attachment.delete()
                raise ValidationError("The uploaded file does not match what was declared.")
            attachment.status = Attachment.Status.UPLOADED
            attachment.save(update_fields=["status"])
        return Response({"id": attachment.id, "status": attachment.status})