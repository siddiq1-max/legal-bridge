from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    lawyer_name = serializers.CharField(source='lawyer.full_name', read_only=True)
    client_name = serializers.CharField(source='client.full_name', read_only=True)
    case_code = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Appointment
        fields = (
            'id',
            'title',
            'appointment_type',
            'case',
            'case_code',
            'lawyer',
            'lawyer_name',
            'client',
            'client_name',
            'scheduled_at',
            'duration_minutes',
            'location_or_link',
            'status',
            'status_display',
            'notes',
            'created_by',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_by', 'created_at', 'updated_at')

    def get_case_code(self, obj):
        return obj.case.case_id if obj.case else None
