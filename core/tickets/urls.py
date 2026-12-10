from django.urls import path

from .views import (
    AttachmentConfirmView,
    AttachmentListCreateView,
    CommentListCreateView,
    TicketDetailView,
    TicketListCreateView,
    TicketStatsView,
)

urlpatterns = [
    path("orgs/<int:org_id>/tickets/", TicketListCreateView.as_view()),
    path("orgs/<int:org_id>/tickets/<int:pk>/", TicketDetailView.as_view()),
    path("orgs/<int:org_id>/tickets/<int:ticket_id>/comments/", CommentListCreateView.as_view()),
    path(
        "orgs/<int:org_id>/tickets/<int:ticket_id>/attachments/",
        AttachmentListCreateView.as_view(),
    ),
    path(
        "orgs/<int:org_id>/tickets/<int:ticket_id>/attachments/<int:pk>/confirm/",
        AttachmentConfirmView.as_view(),
    ),
    path("orgs/<int:org_id>/stats/", TicketStatsView.as_view()),
]