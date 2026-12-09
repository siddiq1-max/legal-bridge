from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from appointments.models import Appointment
from cases.models import CaseActivity, LegalCase
from clients.models import ClientProfile
from documents.models import CaseDocument
from lawyers.models import LawyerProfile

from .forms import (
    AdminUserCreateForm,
    AdminUserUpdateForm,
    LoginForm,
    ProfileUpdateForm,
    StyledPasswordResetForm,
    StyledSetPasswordForm,
    UserRegistrationForm,
)
from .models import User
from .permissions import admin_required


def home_redirect(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return redirect('accounts:login')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = LoginForm(request.POST or None, request=request)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        if not form.cleaned_data.get('remember_me'):
            request.session.set_expiry(0)
        messages.success(request, f'Welcome back, {user.get_display_name()}!')
        next_url = request.GET.get('next')
        return redirect(next_url or 'accounts:dashboard')

    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = UserRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(
            request,
            f'Account created successfully as {user.get_role_display()}. Welcome to Legal Bridge!',
        )
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out.')
    return redirect('accounts:login')


@login_required
def dashboard_view(request):
    user = request.user
    now = timezone.now()

    cases_qs = LegalCase.objects.select_related('client__user', 'assigned_lawyer__user')
    appointments_qs = Appointment.objects.select_related('lawyer__user', 'client__user', 'case')
    documents_qs = CaseDocument.objects.select_related('case', 'uploaded_by')
    activities_qs = CaseActivity.objects.select_related('case', 'user')

    if user.is_lawyer_role and hasattr(user, 'lawyer_profile'):
        lp = user.lawyer_profile
        cases_qs = cases_qs.filter(Q(assigned_lawyer=lp) | Q(created_by=user)).distinct()
        appointments_qs = appointments_qs.filter(lawyer=lp)
        documents_qs = documents_qs.filter(case__in=cases_qs)
        activities_qs = activities_qs.filter(case__in=cases_qs)
    elif user.is_client_role and hasattr(user, 'client_profile'):
        cp = user.client_profile
        cases_qs = cases_qs.filter(client=cp)
        appointments_qs = appointments_qs.filter(client=cp)
        documents_qs = documents_qs.filter(case__in=cases_qs)
        activities_qs = activities_qs.filter(case__in=cases_qs)

    total_cases = cases_qs.count()
    pending_cases = cases_qs.filter(status=LegalCase.Status.PENDING).count()
    in_progress_cases = cases_qs.filter(status=LegalCase.Status.IN_PROGRESS).count()
    completed_cases = cases_qs.filter(status=LegalCase.Status.COMPLETED).count()

    upcoming_appointments = appointments_qs.filter(
        scheduled_at__gte=now,
        status__in=[Appointment.Status.SCHEDULED, Appointment.Status.CONFIRMED],
    ).order_by('scheduled_at')[:6]

    category_stats = list(
        cases_qs.values('category')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    context = {
        'total_users': User.objects.count() if user.is_admin_role else None,
        'total_lawyers': LawyerProfile.objects.count() if user.is_admin_role else None,
        'total_clients': ClientProfile.objects.count() if user.is_admin_role else None,
        'total_cases': total_cases,
        'pending_cases': pending_cases,
        'in_progress_cases': in_progress_cases,
        'completed_cases': completed_cases,
        'total_documents': documents_qs.count(),
        'upcoming_appointments_count': appointments_qs.filter(
            scheduled_at__gte=now,
            status__in=[Appointment.Status.SCHEDULED, Appointment.Status.CONFIRMED],
        ).count(),
        'recent_cases': cases_qs[:6],
        'recent_activities': activities_qs[:8],
        'upcoming_appointments': upcoming_appointments,
        'category_stats': category_stats,
    }
    return render(request, 'dashboard.html', context)


@login_required
def profile_view(request):
    form = ProfileUpdateForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your profile has been updated.')
        return redirect('accounts:profile')

    return render(request, 'accounts/profile.html', {'form': form})


@admin_required
def user_list_view(request):
    query = request.GET.get('q', '').strip()
    role = request.GET.get('role', '').strip()
    users = User.objects.all()

    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    if role:
        users = users.filter(role=role)

    return render(
        request,
        'accounts/user_list.html',
        {
            'users': users,
            'query': query,
            'selected_role': role,
            'role_choices': User.Role.choices,
        },
    )


@admin_required
def user_create_view(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'User {user.username} created successfully.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'is_create': True})


@admin_required
def user_edit_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    form = AdminUserUpdateForm(request.POST or None, instance=target_user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'User {target_user.username} updated.')
        return redirect('accounts:user_list')
    return render(
        request,
        'accounts/user_form.html',
        {'form': form, 'target_user': target_user, 'is_create': False},
    )


class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/password_reset_email.html'
    subject_template_name = 'accounts/password_reset_subject.txt'
    form_class = StyledPasswordResetForm
    success_url = reverse_lazy('accounts:password_reset_done')


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    form_class = StyledSetPasswordForm
    success_url = reverse_lazy('accounts:password_reset_complete')


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'
