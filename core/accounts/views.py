from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegisterSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    def get(self, request):
        memberships = request.user.memberships.select_related("organization")
        return Response({
            "email": request.user.email,
            "organizations": [
                {"id": m.organization_id, "name": m.organization.name, "role": m.role}
                for m in memberships
            ],
        })