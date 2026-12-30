from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from accounts.models import User

from .models import Invitation, Membership, Team


class MemberSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email")

    class Meta:
        model = Membership
        fields = ["id", "email", "role"]


class InvitationSerializer(serializers.ModelSerializer):
    role = serializers.ChoiceField(choices=["agent", "member"])

    class Meta:
        model = Invitation
        fields = ["email", "role"]

    def validate_email(self, value):
        return value.lower()

    def validate(self, data):
        org_id = self.context["view"].kwargs["org_id"]
        if Membership.objects.filter(
            organization_id=org_id, user__email=data["email"]
        ).exists():
            raise serializers.ValidationError({"email": "Already a member."})
        if Invitation.objects.filter(
            organization_id=org_id,
            email=data["email"],
            accepted_at=None,
            created_at__gte=timezone.now() - timedelta(days=7),
        ).exists():
            raise serializers.ValidationError({"email": "Invite already pending."})
        return data


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.UUIDField()
    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError("Use at least 8 characters.")
        return value

    @transaction.atomic
    def create(self, data):
        invite = Invitation.objects.select_for_update().filter(
            token=data["token"],
            accepted_at=None,
            created_at__gte=timezone.now() - timedelta(days=7),
        ).first()
        if not invite:
            raise serializers.ValidationError({"token": "Invalid or expired invite."})

        email = invite.email.lower()
        user = User.objects.filter(email=email).first()
        if user is None:
            try:
                validate_password(data["password"])
            except DjangoValidationError as error:
                raise serializers.ValidationError({"password": error.messages}) from error
            user = User.objects.create_user(email=email, password=data["password"])
        elif not user.check_password(data["password"]):
            raise serializers.ValidationError({"password": "Wrong password."})

        membership, _ = Membership.objects.get_or_create(
            user=user, organization=invite.organization, defaults={"role": invite.role}
        )
        invite.accepted_at = timezone.now()
        invite.save(update_fields=["accepted_at"])
        return membership

    def to_representation(self, membership):
        return {"organization": membership.organization_id, "role": membership.role}


class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["id", "name"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name is required.")
        org_id = self.context["view"].kwargs["org_id"]
        clash = Team.objects.filter(organization_id=org_id, name__iexact=value)
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError("A team with this name already exists.")
        return value


class TeamStaffSerializer(TeamSerializer):
    members = serializers.SerializerMethodField()

    class Meta(TeamSerializer.Meta):
        fields = ["id", "name", "members"]

    def get_members(self, team):
        return sorted(m.id for m in team.members.all())  # uses the prefetch, no extra queries


class TeamMembersSerializer(serializers.Serializer):
    membership_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), max_length=100
    )

    def validate_membership_ids(self, ids):
        found = list(
            Membership.objects.filter(
                organization_id=self.context["org_id"],
                id__in=set(ids),
                role__in=[Membership.Role.OWNER, Membership.Role.AGENT],
            )
        )
        if len(found) != len(set(ids)):
            raise serializers.ValidationError("Choose owners or agents of this organization.")
        return found