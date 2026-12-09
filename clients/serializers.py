from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import ClientProfile

User = get_user_model()


class ClientProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()
    total_cases = serializers.SerializerMethodField()

    class Meta:
        model = ClientProfile
        fields = (
            'id',
            'user',
            'full_name',
            'company_name',
            'date_of_birth',
            'occupation',
            'id_proof_number',
            'emergency_contact_name',
            'emergency_contact_phone',
            'notes',
            'total_cases',
            'created_at',
            'updated_at',
        )

    def get_total_cases(self, obj):
        return obj.cases.count()


class ClientCreateSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = ClientProfile
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'password',
            'company_name',
            'date_of_birth',
            'occupation',
            'id_proof_number',
            'emergency_contact_name',
            'emergency_contact_phone',
            'notes',
        )

    def create(self, validated_data):
        user_fields = {
            'username': validated_data.pop('username'),
            'email': validated_data.pop('email'),
            'first_name': validated_data.pop('first_name'),
            'last_name': validated_data.pop('last_name'),
            'phone': validated_data.pop('phone', ''),
            'role': User.Role.CLIENT,
        }
        password = validated_data.pop('password')
        with transaction.atomic():
            user = User.objects.create_user(password=password, **user_fields)
            profile = user.client_profile
            for attr, val in validated_data.items():
                setattr(profile, attr, val)
            profile.save()
        return profile
