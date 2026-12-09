from django.contrib import admin

from .models import AIInteractionLog


@admin.register(AIInteractionLog)
class AIInteractionLogAdmin(admin.ModelAdmin):
    list_display = ('task_type', 'user', 'case', 'document', 'provider', 'model_name', 'created_at')
    list_filter = ('task_type', 'provider', 'created_at')
    search_fields = ('query_text', 'response_text')
