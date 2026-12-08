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


class TicketUpdateSerializer(TicketSerializer):
    class Meta(TicketSerializer.Meta):
        read_only_fields = ["title", "description", "due_at", "created_by", "created_at"]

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