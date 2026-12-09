from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import RegisterSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"


class LoginView(TokenObtainPairView):
    throttle_scope = "auth"


class MeView(APIView):
    def get(self, request):
        memberships = request.user.memberships.select_related("organization")
        return Response({
            "id": request.user.id,
            "email": request.user.email,
            "organizations": [
                {"id": m.organization_id, "membership_id": m.id,
                 "name": m.organization.name, "role": m.role}
                for m in memberships
            ],
        })