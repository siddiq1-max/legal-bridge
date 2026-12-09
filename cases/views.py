from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import admin_required
from lawyers.models import LawyerProfile
from .forms import CaseNoteForm, LegalCaseForm
from .models import CaseActivity, LegalCase
from .services import can_edit_case, get_accessible_cases


@login_required
def case_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    category = request.GET.get('category', '').strip()
    priority = request.GET.get('priority', '').strip()
    lawyer_id = request.GET.get('lawyer', '').strip()

    cases = get_accessible_cases(request.user)

    if query:
        cases = cases.filter(
            Q(case_id__icontains=query)
            | Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(court_name__icontains=query)
            | Q(opposing_party__icontains=query)
            | Q(client__user__first_name__icontains=query)
            | Q(client__user__last_name__icontains=query)
            | Q(assigned_lawyer__user__first_name__icontains=query)
            | Q(assigned_lawyer__user__last_name__icontains=query)
        )
    if status:
        cases = cases.filter(status=status)
    if category:
        cases = cases.filter(category=category)
    if priority:
        cases = cases.filter(priority=priority)
    if lawyer_id and lawyer_id.isdigit():
        cases = cases.filter(assigned_lawyer_id=int(lawyer_id))

    return render(
        request,
        'cases/case_list.html',
        {
            'cases': cases,
            'query': query,
            'selected_status': status,
            'selected_category': category,
            'selected_priority': priority,
            'selected_lawyer': lawyer_id,
            'status_choices': LegalCase.Status.choices,
            'category_choices': LegalCase.Category.choices,
            'priority_choices': LegalCase.Priority.choices,
            'lawyers': LawyerProfile.objects.select_related('user').all(),
        },
    )


@login_required
def case_create(request):
    form = LegalCaseForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        legal_case = form.save(commit=False)
        legal_case.created_by = request.user
        if request.user.is_client_role and hasattr(request.user, 'client_profile'):
            legal_case.client = request.user.client_profile
            legal_case.status = LegalCase.Status.PENDING
        legal_case.save()

        CaseActivity.objects.create(
            case=legal_case,
            user=request.user,
            action_type=CaseActivity.ActionType.CREATED,
            description=f'Case {legal_case.case_id} filed by {request.user.get_display_name()}.',
        )
        if legal_case.assigned_lawyer:
            CaseActivity.objects.create(
                case=legal_case,
                user=request.user,
                action_type=CaseActivity.ActionType.LAWYER_ASSIGNED,
                description=f'Assigned to lawyer {legal_case.assigned_lawyer.full_name}.',
            )
        messages.success(request, f'Case {legal_case.case_id} created successfully.')
        return redirect('cases:case_detail', pk=legal_case.pk)

    return render(request, 'cases/case_form.html', {'form': form, 'is_create': True})


@login_required
def case_detail(request, pk):
    legal_case = get_object_or_404(get_accessible_cases(request.user), pk=pk)
    activities = legal_case.activities.select_related('user').all()
    documents = legal_case.documents.select_related('uploaded_by').all()
    appointments = legal_case.appointments.select_related('lawyer__user', 'client__user').all()
    note_form = CaseNoteForm()

    if request.method == 'POST' and 'add_note' in request.POST:
        note_form = CaseNoteForm(request.POST)
        if note_form.is_valid():
            activity = note_form.save(commit=False)
            activity.case = legal_case
            activity.user = request.user
            activity.action_type = CaseActivity.ActionType.NOTE_ADDED
            activity.save()
            messages.success(request, 'Case activity note added.')
            return redirect('cases:case_detail', pk=legal_case.pk)

    return render(
        request,
        'cases/case_detail.html',
        {
            'case': legal_case,
            'activities': activities,
            'documents': documents,
            'appointments': appointments,
            'note_form': note_form,
            'can_edit': can_edit_case(request.user, legal_case),
        },
    )


@login_required
def case_update(request, pk):
    legal_case = get_object_or_404(get_accessible_cases(request.user), pk=pk)
    if not can_edit_case(request.user, legal_case):
        messages.error(request, 'You do not have permission to edit this case.')
        return redirect('cases:case_detail', pk=legal_case.pk)

    old_status = legal_case.status
    old_lawyer_id = legal_case.assigned_lawyer_id
    form = LegalCaseForm(request.POST or None, instance=legal_case, user=request.user)

    if request.method == 'POST' and form.is_valid():
        updated_case = form.save()
        if updated_case.status != old_status:
            CaseActivity.objects.create(
                case=updated_case,
                user=request.user,
                action_type=CaseActivity.ActionType.STATUS_CHANGED,
                description=f'Status changed from {old_status} to {updated_case.get_status_display()}.',
            )
        if updated_case.assigned_lawyer_id != old_lawyer_id and updated_case.assigned_lawyer:
            CaseActivity.objects.create(
                case=updated_case,
                user=request.user,
                action_type=CaseActivity.ActionType.LAWYER_ASSIGNED,
                description=f'Assigned to lawyer {updated_case.assigned_lawyer.full_name}.',
            )
        if updated_case.status == old_status and updated_case.assigned_lawyer_id == old_lawyer_id:
            CaseActivity.objects.create(
                case=updated_case,
                user=request.user,
                action_type=CaseActivity.ActionType.UPDATED,
                description=f'Case details updated by {request.user.get_display_name()}.',
            )
        messages.success(request, f'Case {updated_case.case_id} updated.')
        return redirect('cases:case_detail', pk=updated_case.pk)

    return render(
        request,
        'cases/case_form.html',
        {'form': form, 'case': legal_case, 'is_create': False},
    )


@admin_required
def case_delete(request, pk):
    legal_case = get_object_or_404(LegalCase, pk=pk)
    if request.method == 'POST':
        cid = legal_case.case_id
        legal_case.delete()
        messages.success(request, f'Case {cid} deleted.')
        return redirect('cases:case_list')
    return render(request, 'cases/case_confirm_delete.html', {'case': legal_case})
