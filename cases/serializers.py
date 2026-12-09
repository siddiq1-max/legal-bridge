from rest_framework import serializers

from .models import CaseActivity, LegalCase


class CaseActivitySerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    action_type_display = serializers.CharField(source='get_action_type_display', read_only=True)

    class Meta:
        model = CaseActivity
        fields = ('id', 'case', 'user', 'user_name', 'action_type', 'action_type_display', 'description', 'created_at')
        read_only_fields = ('id', 'user', 'created_at')

    def get_user_name(self, obj):
        return obj.user.get_display_name() if obj.user else 'System'


class LegalCaseSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.full_name', read_only=True)
    lawyer_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)

    class Meta:
        model = LegalCase
        fields = (
            'id',
            'case_id',
            'title',
            'description',
            'category',
            'status',
            'status_display',
            'priority',
            'priority_display',
            'client',
            'client_name',
            'assigned_lawyer',
            'lawyer_name',
            'created_by',
            'filing_date',
            'hearing_date',
            'court_name',
            'opposing_party',
            'ai_summary',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'case_id', 'created_by', 'created_at', 'updated_at')

    def get_lawyer_name(self, obj):
        return obj.assigned_lawyer.full_name if obj.assigned_lawyer else None
