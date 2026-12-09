from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import admin_required
from cases.models import CaseActivity, LegalCase
from .forms import AssignCaseForm, LawyerCreateForm, LawyerUpdateForm
from .models import LawyerProfile

User = get_user_model()


@login_required
def lawyer_list(request):
    query = request.GET.get('q', '').strip()
    specialization = request.GET.get('specialization', '').strip()
    availability = request.GET.get('availability', '').strip()

    lawyers = LawyerProfile.objects.select_related('user').annotate(
        total_cases=Count('assigned_cases', distinct=True),
        active_cases=Count(
            'assigned_cases',
            filter=Q(assigned_cases__status__in=[LegalCase.Status.PENDING, LegalCase.Status.IN_PROGRESS]),
            distinct=True,
        ),
    )

    if query:
        lawyers = lawyers.filter(
            Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__email__icontains=query)
            | Q(bar_registration_number__icontains=query)
            | Q(office_location__icontains=query)
        )
    if specialization:
        lawyers = lawyers.filter(specialization=specialization)
    if availability:
        lawyers = lawyers.filter(availability_status=availability)

    return render(
        request,
        'lawyers/lawyer_list.html',
        {
            'lawyers': lawyers,
            'query': query,
            'selected_specialization': specialization,
            'selected_availability': availability,
            'specializations': LawyerProfile.Specialization.choices,
            'availabilities': LawyerProfile.Availability.choices,
        },
    )


@admin_required
def lawyer_create(request):
    form = LawyerCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                phone=form.cleaned_data.get('phone', ''),
                address=form.cleaned_data.get('address', ''),
                role=User.Role.LAWYER,
            )
            profile = user.lawyer_profile
            for field in (
                'bar_registration_number',
                'specialization',
                'experience_years',
                'qualification',
                'office_location',
                'hourly_rate',
                'availability_status',
                'bio',
                'is_verified',
            ):
                setattr(profile, field, form.cleaned_data[field])
            profile.save()
        messages.success(request, f'Lawyer {profile.full_name} added successfully.')
        return redirect('lawyers:lawyer_detail', pk=profile.pk)

    return render(request, 'lawyers/lawyer_form.html', {'form': form, 'is_create': True})


@login_required
def lawyer_detail(request, pk):
    lawyer = get_object_or_404(LawyerProfile.objects.select_related('user'), pk=pk)
    assigned_cases = lawyer.assigned_cases.select_related('client__user').order_by('-created_at')
    appointments = lawyer.appointments.select_related('client__user', 'case').order_by('scheduled_at')[:8]
    assign_form = AssignCaseForm() if request.user.is_admin_role else None

    return render(
        request,
        'lawyers/lawyer_detail.html',
        {
            'lawyer': lawyer,
            'assigned_cases': assigned_cases,
            'appointments': appointments,
            'assign_form': assign_form,
        },
    )


@login_required
def lawyer_update(request, pk):
    lawyer = get_object_or_404(LawyerProfile.objects.select_related('user'), pk=pk)
    if not (request.user.is_admin_role or request.user == lawyer.user):
        messages.error(request, 'You do not have permission to edit this lawyer profile.')
        return redirect('lawyers:lawyer_detail', pk=pk)

    form = LawyerUpdateForm(request.POST or None, instance=lawyer)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = lawyer.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.phone = form.cleaned_data.get('phone', '')
            user.address = form.cleaned_data.get('address', '')
            user.save()
            form.save()
        messages.success(request, f'Lawyer {lawyer.full_name} updated successfully.')
        return redirect('lawyers:lawyer_detail', pk=lawyer.pk)

    return render(
        request,
        'lawyers/lawyer_form.html',
        {'form': form, 'lawyer': lawyer, 'is_create': False},
    )


@admin_required
def lawyer_delete(request, pk):
    lawyer = get_object_or_404(LawyerProfile.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        name = lawyer.full_name
        lawyer.user.delete()
        messages.success(request, f'Lawyer {name} has been removed.')
        return redirect('lawyers:lawyer_list')
    return render(request, 'lawyers/lawyer_confirm_delete.html', {'lawyer': lawyer})


@admin_required
def assign_case_to_lawyer(request, pk):
    lawyer = get_object_or_404(LawyerProfile.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        form = AssignCaseForm(request.POST)
        if form.is_valid():
            case = form.cleaned_data['case']
            case.assigned_lawyer = lawyer
            if case.status == LegalCase.Status.PENDING:
                case.status = LegalCase.Status.IN_PROGRESS
            case.save()
            CaseActivity.objects.create(
                case=case,
                user=request.user,
                action_type=CaseActivity.ActionType.LAWYER_ASSIGNED,
                description=f'Assigned lawyer {lawyer.full_name} ({lawyer.bar_registration_number}).',
            )
            messages.success(request, f'Case {case.case_id} assigned to {lawyer.full_name}.')
    return redirect('lawyers:lawyer_detail', pk=lawyer.pk)
