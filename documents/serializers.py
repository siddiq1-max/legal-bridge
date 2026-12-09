from rest_framework import serializers

from .models import CaseDocument


class CaseDocumentSerializer(serializers.ModelSerializer):
    case_code = serializers.CharField(source='case.case_id', read_only=True)
    uploaded_by_name = serializers.SerializerMethodField()
    readable_file_size = serializers.ReadOnlyField()

    class Meta:
        model = CaseDocument
        fields = (
            'id',
            'case',
            'case_code',
            'uploaded_by',
            'uploaded_by_name',
            'title',
            'category',
            'file',
            'file_size',
            'readable_file_size',
            'file_extension',
            'description',
            'extracted_text',
            'ai_summary',
            'ai_key_info',
            'uploaded_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'uploaded_by',
            'file_size',
            'file_extension',
            'extracted_text',
            'ai_summary',
            'ai_key_info',
            'uploaded_at',
            'updated_at',
        )

    def get_uploaded_by_name(self, obj):
        return obj.uploaded_by.get_display_name() if obj.uploaded_by else None
