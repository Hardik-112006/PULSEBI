from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.audit import log_audit_event
from core.models import AuditLog, Role, User
from core.permissions import IsAdminRole
from core.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    RoleSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """Register a new Data Analyst or Business Manager account."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        AuditLog.objects.create(
            user=user,
            action=AuditLog.ACTION_CREATE,
            entity='User',
            entity_id=str(user.id),
            metadata={'username': user.username, 'role': user.role.code if user.role else None},
        )
        return Response(
            {
                'user': UserSerializer(user).data,
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate user and issue JWT access + refresh tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        user.last_activity_at = timezone.now()
        user.save(update_fields=['last_activity_at'])

        refresh = RefreshToken.for_user(user)
        AuditLog.objects.create(
            user=user,
            action=AuditLog.ACTION_LOGIN,
            entity='User',
            entity_id=str(user.id),
        )
        return Response(
            {
                'user': UserSerializer(user).data,
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                },
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Blacklist the refresh token to invalidate the user session."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            token.blacklist()
        except TokenError as exc:
            return Response(
                {'error': 'Invalid or expired refresh token.', 'details': str(exc), 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_LOGOUT,
            entity='User',
            entity_id=str(request.user.id),
        )
        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class ProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return ProfileUpdateSerializer
        return UserSerializer


class ChangePasswordView(APIView):
    """Allow an authenticated user to change their password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        AuditLog.objects.create(
            user=user,
            action=AuditLog.ACTION_UPDATE,
            entity='UserPassword',
            entity_id=str(user.id),
        )
        return Response({'detail': 'Password updated successfully.'}, status=status.HTTP_200_OK)


class RoleListView(generics.ListAPIView):
    """List available platform roles."""

    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated]


class UserManagementViewSet(viewsets.ModelViewSet):
    """Admin-only user and role management endpoints."""

    queryset = User.objects.select_related('role').all().order_by('id')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def perform_update(self, serializer):
        user = serializer.save()
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_UPDATE,
            'User',
            entity_id=str(user.id),
            metadata={'role': user.role.code if user.role else None, 'is_active': user.is_active},
            request=self.request,
        )

    def perform_destroy(self, instance):
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_DELETE,
            'User',
            entity_id=str(instance.id),
            metadata={'username': instance.username},
            request=self.request,
        )
        instance.delete()
