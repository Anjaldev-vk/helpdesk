from rest_framework.permissions import BasePermission

from .models import Membership


class IsOrgMember(BasePermission):
    def has_permission(self, request, view):
        return Membership.objects.filter(
            user=request.user, organization_id=view.kwargs["org_id"]
        ).exists()


class IsOrgOwner(BasePermission):
    def has_permission(self, request, view):
        return Membership.objects.filter(
            user=request.user,
            organization_id=view.kwargs["org_id"],
            role=Membership.Role.OWNER,
        ).exists()