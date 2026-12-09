from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import admin_required, role_required
from .forms import ClientCreateForm, ClientUpdateForm
from .models import ClientProfile

User = get_user_model()


@role_required('ADMIN', 'LAWYER')
def client_list(request):
    query = request.GET.get('q', '').strip()
    clients = ClientProfile.objects.select_related('user').annotate(
        total_cases=Count('cases', distinct=True),
    )

    if query:
        clients = clients.filter(
            Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__email__icontains=query)
            | Q(user__phone__icontains=query)
            | Q(company_name__icontains=query)
        )

    return render(
        request,
        'clients/client_list.html',
        {'clients': clients, 'query': query},
    )


@role_required('ADMIN', 'LAWYER')
def client_create(request):
    form = ClientCreateForm(request.POST or None)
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
                role=User.Role.CLIENT,
            )
            profile = user.client_profile
            for field in (
                'company_name',
                'date_of_birth',
                'occupation',
                'id_proof_number',
                'emergency_contact_name',
                'emergency_contact_phone',
                'notes',
            ):
                setattr(profile, field, form.cleaned_data[field])
            profile.save()
        messages.success(request, f'Client {profile.full_name} added successfully.')
        return redirect('clients:client_detail', pk=profile.pk)

    return render(request, 'clients/client_form.html', {'form': form, 'is_create': True})


@login_required
def client_detail(request, pk):
    client = get_object_or_404(ClientProfile.objects.select_related('user'), pk=pk)
    if request.user.is_client_role and request.user != client.user:
        messages.error(request, 'You can only view your own client profile.')
        return redirect('accounts:dashboard')

    cases = client.cases.select_related('assigned_lawyer__user').order_by('-created_at')
    appointments = client.appointments.select_related('lawyer__user', 'case').order_by('-scheduled_at')[:8]

    return render(
        request,
        'clients/client_detail.html',
        {
            'client': client,
            'cases': cases,
            'appointments': appointments,
        },
    )


@login_required
def client_update(request, pk):
    client = get_object_or_404(ClientProfile.objects.select_related('user'), pk=pk)
    if not (request.user.is_admin_role or request.user.is_lawyer_role or request.user == client.user):
        messages.error(request, 'You do not have permission to edit this client.')
        return redirect('accounts:dashboard')

    form = ClientUpdateForm(request.POST or None, instance=client)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = client.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.phone = form.cleaned_data.get('phone', '')
            user.address = form.cleaned_data.get('address', '')
            user.save()
            form.save()
        messages.success(request, f'Client {client.full_name} updated successfully.')
        return redirect('clients:client_detail', pk=client.pk)

    return render(
        request,
        'clients/client_form.html',
        {'form': form, 'client': client, 'is_create': False},
    )


@admin_required
def client_delete(request, pk):
    client = get_object_or_404(ClientProfile.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        name = client.full_name
        client.user.delete()
        messages.success(request, f'Client record for {name} deleted.')
        return redirect('clients:client_list')
    return render(request, 'clients/client_confirm_delete.html', {'client': client})
