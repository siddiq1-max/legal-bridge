from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from cases.models import CaseActivity
from .forms import AppointmentForm
from .models import Appointment


def _get_accessible_appointments(user):
    qs = Appointment.objects.select_related('lawyer__user', 'client__user', 'case')
    if user.is_admin_role:
        return qs
    if user.is_lawyer_role and hasattr(user, 'lawyer_profile'):
        return qs.filter(lawyer=user.lawyer_profile)
    if user.is_client_role and hasattr(user, 'client_profile'):
        return qs.filter(client=user.client_profile)
    return qs.none()


@login_required
def appointment_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    view_mode = request.GET.get('view', 'upcoming').strip()

    appointments = _get_accessible_appointments(request.user)
    if view_mode == 'upcoming':
        appointments = appointments.filter(
            scheduled_at__gte=timezone.now(),
            status__in=[Appointment.Status.SCHEDULED, Appointment.Status.CONFIRMED],
        )
    if query:
        appointments = appointments.filter(
            Q(title__icontains=query)
            | Q(location_or_link__icontains=query)
            | Q(lawyer__user__first_name__icontains=query)
            | Q(client__user__first_name__icontains=query)
            | Q(case__case_id__icontains=query)
        )
    if status:
        appointments = appointments.filter(status=status)

    return render(
        request,
        'appointments/appointment_list.html',
        {
            'appointments': appointments,
            'query': query,
            'selected_status': status,
            'view_mode': view_mode,
            'status_choices': Appointment.Status.choices,
        },
    )


@login_required
def appointment_create(request):
    initial = {}
    case_id = request.GET.get('case')
    if case_id and case_id.isdigit():
        initial['case'] = int(case_id)

    form = AppointmentForm(request.POST or None, user=request.user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        appt = form.save(commit=False)
        appt.created_by = request.user
        if request.user.is_client_role and hasattr(request.user, 'client_profile'):
            appt.client = request.user.client_profile
        appt.save()

        if appt.case:
            CaseActivity.objects.create(
                case=appt.case,
                user=request.user,
                action_type=CaseActivity.ActionType.APPOINTMENT_SCHEDULED,
                description=f'Appointment "{appt.title}" scheduled for {appt.scheduled_at:%Y-%m-%d %H:%M}.',
            )
        messages.success(request, f'Appointment "{appt.title}" scheduled.')
        return redirect('appointments:appointment_list')

    return render(request, 'appointments/appointment_form.html', {'form': form, 'is_create': True})


@login_required
def appointment_update(request, pk):
    appt = get_object_or_404(_get_accessible_appointments(request.user), pk=pk)
    form = AppointmentForm(request.POST or None, instance=appt, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Appointment "{appt.title}" updated.')
        return redirect('appointments:appointment_list')

    return render(
        request,
        'appointments/appointment_form.html',
        {'form': form, 'appointment': appt, 'is_create': False},
    )


@login_required
def appointment_cancel(request, pk):
    appt = get_object_or_404(_get_accessible_appointments(request.user), pk=pk)
    if request.method == 'POST':
        appt.status = Appointment.Status.CANCELLED
        appt.save(update_fields=['status', 'updated_at'])
        messages.warning(request, f'Appointment "{appt.title}" has been cancelled.')
        return redirect('appointments:appointment_list')
    return render(request, 'appointments/appointment_confirm_cancel.html', {'appointment': appt})
