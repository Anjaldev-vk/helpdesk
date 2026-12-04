from django.urls import path

from .views import AcceptInvitationView, InviteView, MemberListView

urlpatterns = [
    path("orgs/<int:org_id>/members/", MemberListView.as_view()),
    path("orgs/<int:org_id>/invitations/", InviteView.as_view()),
    path("invitations/accept/", AcceptInvitationView.as_view()),
]