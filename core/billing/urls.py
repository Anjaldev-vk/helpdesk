from django.urls import path

from .views import BillingStatusView, CreateOrderView, razorpay_webhook

urlpatterns = [
    path("orgs/<int:org_id>/billing/", BillingStatusView.as_view()),
    path("orgs/<int:org_id>/billing/orders/", CreateOrderView.as_view()),
    path("billing/webhook/", razorpay_webhook),
]
