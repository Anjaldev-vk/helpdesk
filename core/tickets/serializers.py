from rest_framework import serializers

from .models import Comment, Ticket

ALLOWED_STATUS_CHANGES = {
    "open": ["in_progress", "closed"],
    "in_progress": ["open", "resolved"],
    "resolved": ["in_progress", "closed"],
    "closed": [],
}


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = [
            "id", "title", "description", "priority", "team",
            "assignee", "status", "due_at", "created_by", "created_at",
        ]
        read_only_fields = ["assignee", "status", "due_at", "created_by", "created_at"]

    def validate_team(self, team):
        if team and team.organization_id != self.context["view"].kwargs["org_id"]:
            raise serializers.ValidationError("Team not found in this organization.")
        return team


AI_FIELDS = [
    "ai_category", "ai_priority", "ai_draft",
    "ai_sources", "ai_needs_human", "ai_analyzed_at",
]


class TicketAgentSerializer(TicketSerializer):
    class Meta(TicketSerializer.Meta):
        fields = TicketSerializer.Meta.fields + AI_FIELDS
        read_only_fields = TicketSerializer.Meta.read_only_fields + AI_FIELDS


class TicketUpdateSerializer(TicketAgentSerializer):
    class Meta(TicketAgentSerializer.Meta):
        read_only_fields = [
            "title", "description", "due_at", "created_by", "created_at",
        ] + AI_FIELDS

    def validate_assignee(self, member):
        if member and (
            member.organization_id != self.context["view"].kwargs["org_id"]
            or member.role == "member"
        ):
            raise serializers.ValidationError("Choose an agent or owner of this organization.")
        return member

    def validate_status(self, status):
        current = self.instance.status
        if status != current and status not in ALLOWED_STATUS_CHANGES[current]:
            raise serializers.ValidationError(f"Cannot change from {current} to {status}.")
        return status


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["id", "body", "is_internal", "author", "created_at"]
        read_only_fields = ["author", "created_at"]


ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png", "text/plain"]
MAX_SIZE = 10 * 1024 * 1024


class AttachmentCreateSerializer(serializers.Serializer):
    filename = serializers.CharField(max_length=255)
    content_type = serializers.ChoiceField(choices=ALLOWED_TYPES)
    size = serializers.IntegerField(min_value=1, max_value=MAX_SIZE)