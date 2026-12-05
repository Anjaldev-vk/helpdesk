from django_filters import rest_framework as filters

from .models import Ticket


class TicketFilter(filters.FilterSet):
    # Plain numbers, so no dropdown lists other companies' teams or members
    team = filters.NumberFilter(field_name="team_id")
    assignee = filters.NumberFilter(field_name="assignee_id")

    class Meta:
        model = Ticket
        fields = ["status", "priority"]