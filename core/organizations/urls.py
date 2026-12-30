from django.urls import path

from .views import (
    AcceptInvitationView,
    InviteView,
    MemberListView,
    TeamDetailView,
    TeamListCreateView,
    TeamMembersView,
)

urlpatterns = [
    path("orgs/<int:org_id>/members/", MemberListView.as_view()),
    path("orgs/<int:org_id>/invitations/", InviteView.as_view()),
    path("invitations/accept/", AcceptInvitationView.as_view()),
    path("orgs/<int:org_id>/teams/", TeamListCreateView.as_view()),
    path("orgs/<int:org_id>/teams/<int:pk>/", TeamDetailView.as_view()),
    path("orgs/<int:org_id>/teams/<int:pk>/members/", TeamMembersView.as_view()),
]
