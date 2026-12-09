from django.contrib import admin

from .models import CaseActivity, LegalCase


class CaseActivityInline(admin.TabularInline):
    model = CaseActivity
    extra = 0
    readonly_fields = ('user', 'action_type', 'description', 'created_at')


@admin.register(LegalCase)
class LegalCaseAdmin(admin.ModelAdmin):
    list_display = (
        'case_id',
        'title',
        'category',
        'status',
        'priority',
        'client',
        'assigned_lawyer',
        'filing_date',
        'hearing_date',
    )
    list_filter = ('status', 'category', 'priority', 'filing_date')
    search_fields = (
        'case_id',
        'title',
        'description',
        'court_name',
        'client__user__first_name',
        'client__user__last_name',
    )
    readonly_fields = ('case_id', 'created_at', 'updated_at')
    inlines = [CaseActivityInline]


@admin.register(CaseActivity)
class CaseActivityAdmin(admin.ModelAdmin):
    list_display = ('case', 'action_type', 'user', 'created_at')
    list_filter = ('action_type', 'created_at')
    search_fields = ('case__case_id', 'description')
