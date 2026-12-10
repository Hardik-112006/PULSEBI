from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from core.models import Role, User


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'code', 'name', 'description', 'permissions']
        read_only_fields = ['id']


class UserSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    role_code = serializers.SlugRelatedField(
        source='role',
        slug_field='code',
        queryset=Role.objects.all(),
        write_only=True,
        required=False,
    )
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'job_title',
            'department',
            'role',
            'role_code',
            'is_active',
            'date_joined',
            'last_activity_at',
            'created_at',
        ]
        read_only_fields = ['id', 'date_joined', 'last_activity_at', 'created_at']

    def get_full_name(self, obj) -> str:
        return obj.get_full_name().strip() or obj.username


class AdminUserCreateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    role_code = serializers.ChoiceField(
        choices=[Role.ADMIN, Role.DATA_ANALYST, Role.BUSINESS_MANAGER],
        write_only=True,
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password',
            'full_name',
            'first_name',
            'last_name',
            'department',
            'job_title',
            'is_active',
            'role_code',
        ]

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        full_name = validated_data.pop('full_name', '').strip()
        role_code = validated_data.pop('role_code')
        password = validated_data.pop('password')

        if full_name and not validated_data.get('first_name'):
            parts = full_name.split(None, 1)
            validated_data['first_name'] = parts[0]
            validated_data['last_name'] = parts[1] if len(parts) > 1 else ''

        role, _ = Role.objects.get_or_create(
            code=role_code,
            defaults={'name': dict(Role.ROLE_CHOICES).get(role_code, role_code)},
        )
        user = User(**validated_data, role=role)
        user.set_password(password)
        user.save()
        return user


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    role_code = serializers.ChoiceField(
        choices=[Role.BUSINESS_MANAGER, Role.DATA_ANALYST],
        required=False,
        default=Role.DATA_ANALYST,
        write_only=True,
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password',
            'password_confirm',
            'first_name',
            'last_name',
            'job_title',
            'department',
            'role_code',
        ]

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        temp_user = User(
            username=attrs.get('username', ''),
            email=attrs.get('email', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )
        validate_password(attrs['password'], user=temp_user)
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        role_code = validated_data.pop('role_code', Role.DATA_ANALYST)
        password = validated_data.pop('password')

        role, _ = Role.objects.get_or_create(
            code=role_code,
            defaults={'name': dict(Role.ROLE_CHOICES).get(role_code, role_code)},
        )

        user = User(**validated_data, role=role)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(
            username=attrs.get('username'),
            password=attrs.get('password'),
        )
        if not user:
            raise serializers.ValidationError('Invalid username or password.')
        if not user.is_active:
            raise serializers.ValidationError('User account is disabled.')
        attrs['user'] = user
        return attrs


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'job_title', 'department']


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({'current_password': 'Current password is incorrect.'})
        if attrs['new_password'] == attrs['current_password']:
            raise serializers.ValidationError(
                {'new_password': 'New password must be different from your current password.'}
            )
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'New passwords do not match.'})
        validate_password(attrs['new_password'], user=user)
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
