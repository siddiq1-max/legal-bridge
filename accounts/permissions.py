from functools import wraps

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect
from rest_framework import permissions


def role_required(*allowed_roles):
    """Decorator enforcing authenticated user belongs to one of allowed_roles."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(
                request,
                'You do not have permission to access that resource.',
            )
            return redirect('accounts:dashboard')

        return _wrapped

    return decorator


def admin_required(view_func):
    return role_required('ADMIN')(view_func)


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    allowed_roles = ()

    def test_func(self):
        user = self.request.user
        return user.is_superuser or user.role in self.allowed_roles

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(
                self.request,
                'You do not have permission to access that resource.',
            )
            return redirect('accounts:dashboard')
        return super().handle_no_permission()


class IsAdminRole(permissions.BasePermission):
    """DRF permission allowing only Admin users."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or request.user.role == 'ADMIN')
        )


class IsAdminOrLawyer(permissions.BasePermission):
    """DRF permission allowing Admin or Lawyer users."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or request.user.role in ('ADMIN', 'LAWYER')
            )
        )
