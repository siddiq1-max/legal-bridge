from django.contrib import admin

from .models import CaseDocument


@admin.register(CaseDocument)
class CaseDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'case', 'category', 'file_extension', 'uploaded_by', 'uploaded_at')
    list_filter = ('category', 'file_extension', 'uploaded_at')
    search_fields = ('title', 'case__case_id', 'case__title', 'description')
