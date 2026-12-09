from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import LawyerProfile

User = get_user_model()


class LawyerProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()
    total_cases = serializers.SerializerMethodField()

    class Meta:
        model = LawyerProfile
        fields = (
            'id',
            'user',
            'full_name',
            'bar_registration_number',
            'specialization',
            'experience_years',
            'qualification',
            'office_location',
            'hourly_rate',
            'availability_status',
            'bio',
            'is_verified',
            'total_cases',
            'created_at',
            'updated_at',
        )

    def get_total_cases(self, obj):
        return obj.assigned_cases.count()


class LawyerCreateSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = LawyerProfile
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'password',
            'bar_registration_number',
            'specialization',
            'experience_years',
            'qualification',
            'office_location',
            'hourly_rate',
            'availability_status',
            'bio',
            'is_verified',
        )

    def create(self, validated_data):
        user_fields = {
            'username': validated_data.pop('username'),
            'email': validated_data.pop('email'),
            'first_name': validated_data.pop('first_name'),
            'last_name': validated_data.pop('last_name'),
            'phone': validated_data.pop('phone', ''),
            'role': User.Role.LAWYER,
        }
        password = validated_data.pop('password')
        with transaction.atomic():
            user = User.objects.create_user(password=password, **user_fields)
            profile = user.lawyer_profile
            for attr, val in validated_data.items():
                setattr(profile, attr, val)
            profile.save()
        return profile
