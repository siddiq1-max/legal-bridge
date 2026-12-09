from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'appointment_type', 'lawyer', 'client', 'scheduled_at', 'status')
    list_filter = ('status', 'appointment_type', 'scheduled_at')
    search_fields = ('title', 'lawyer__user__first_name', 'client__user__first_name', 'case__case_id')
