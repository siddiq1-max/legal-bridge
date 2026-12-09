from django.contrib import admin

from .models import LawyerProfile


@admin.register(LawyerProfile)
class LawyerProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'bar_registration_number',
        'specialization',
        'experience_years',
        'availability_status',
        'is_verified',
    )
    list_filter = ('specialization', 'availability_status', 'is_verified')
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'bar_registration_number',
    )
