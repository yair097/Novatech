from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.models import User

from .models import Incident
from .permissions import IsAnalystOrAdminForUpdate
from .serializers import (
    IncidentCreateSerializer,
    IncidentReadSerializer,
    IncidentUpdateSerializer,
)


class IncidentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ["get", "post", "patch", "head", "options"]
    permission_classes = [IsAuthenticated, IsAnalystOrAdminForUpdate]

    def get_queryset(self):
        queryset = Incident.objects.select_related("reporter").order_by("id")
        user = self.request.user
        if user.role == User.Role.EMPLOYEE:
            return queryset.filter(reporter=user)
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return IncidentCreateSerializer
        if self.action == "partial_update":
            return IncidentUpdateSerializer
        if self.request.user.role == User.Role.EMPLOYEE:
            return IncidentReadSerializer
        return IncidentCreateSerializer

    def perform_create(self, serializer):
        serializer.save(
            reporter=self.request.user,
            status=Incident.Status.OPEN,
            severity=Incident.Severity.LOW,
            internal_notes="",
        )