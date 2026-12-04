from django.urls import path

from .views import TicketDetailView, TicketListCreateView, CommentListCreateView

urlpatterns = [
    path("orgs/<int:org_id>/tickets/", TicketListCreateView.as_view()),
    path("orgs/<int:org_id>/tickets/<int:pk>/", TicketDetailView.as_view()),
    path("orgs/<int:org_id>/tickets/<int:ticket_id>/comments/", CommentListCreateView.as_view()),
]