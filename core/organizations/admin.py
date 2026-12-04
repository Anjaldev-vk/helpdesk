from django.contrib import admin

from .models import Membership, Organization, Team

admin.site.register([Organization, Membership, Team])