from rest_framework import serializers

from .models import Incident

TEXT_MAX_LENGTH = 3000

INCIDENT_FIELDS = [
    "id",
    "title",
    "description",
    "reporter",
    "status",
    "severity",
    "internal_notes",
    "created_at",
    "updated_at",
]


class IncidentCreateSerializer(serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
    description = serializers.CharField(max_length=TEXT_MAX_LENGTH)

    class Meta:
        model = Incident
        fields = INCIDENT_FIELDS
        read_only_fields = [
            "id",
            "status",
            "severity",
            "internal_notes",
            "created_at",
            "updated_at",
        ]


class IncidentUpdateSerializer(serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
    internal_notes = serializers.CharField(
        max_length=TEXT_MAX_LENGTH, allow_blank=True, required=False
    )

    class Meta:
        model = Incident
        fields = INCIDENT_FIELDS
        read_only_fields = [
            "id",
            "title",
            "description",
            "created_at",
            "updated_at",
        ]

class IncidentReadSerializer(serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
   

    class Meta:
        model = Incident
        fields = INCIDENT_FIELDS
        read_only_fields = [
            "id",
            "title",
            "description",
            "reporter",
            "status",
            "severity",
            "created_at",
            "updated_at",
        ]
