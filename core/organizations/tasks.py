from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Invitation


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_invitation_email(invitation_id):
    invite = Invitation.objects.select_related("organization").filter(
        id=invitation_id, accepted_at=None
    ).first()
    if invite is None:  # accepted or deleted since it was queued
        return
    link = f"{settings.FRONTEND_URL}/accept-invite?token={invite.token}"
    send_mail(
        subject=f"You're invited to {invite.organization.name} on DeskPilot",
        message=f"Open this link to join: {link}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[invite.email],
    )
