from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.audit import log_audit_event
from core.models import (
    AIAnalytics,
    AuditLog,
    DataProcessingRun,
    Dataset,
    DataSource,
    Role,
    User,
)
from core.permissions import IsAdminRole
from core.serializers import (
    AdminUserCreateSerializer,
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


class RoleManagementViewSet(viewsets.ModelViewSet):
    """Admin-only role and permission configuration."""

    queryset = Role.objects.annotate(user_count=Count('users')).all().order_by('id')
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]
    http_method_names = ['get', 'patch', 'head', 'options']


class UserManagementViewSet(viewsets.ModelViewSet):
    """Admin-only user and role management endpoints."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = User.objects.select_related('role').all().order_by('-date_joined')
        search = self.request.query_params.get('search', '').strip()
        role_code = self.request.query_params.get('role', '').strip()
        is_active = self.request.query_params.get('is_active', '').strip().lower()

        if search:
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(department__icontains=search)
            )
        if role_code:
            qs = qs.filter(role__code=role_code)
        if is_active in ('true', 'false'):
            qs = qs.filter(is_active=(is_active == 'true'))
        return qs

    def get_serializer_class(self):
        if self.action == 'create':
            return AdminUserCreateSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_audit_event(
            request.user,
            AuditLog.ACTION_CREATE,
            'User',
            entity_id=str(user.id),
            metadata={'username': user.username, 'role': user.role.code if user.role else None},
            request=request,
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        counts = {code: 0 for code, _ in Role.ROLE_CHOICES}
        for row in User.objects.values('role__code').annotate(total=Count('id')):
            if row['role__code'] in counts:
                counts[row['role__code']] = row['total']
        return Response(
            {
                'total_users': User.objects.count(),
                'active_users': User.objects.filter(is_active=True).count(),
                'role_counts': counts,
            },
            status=status.HTTP_200_OK,
        )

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


class AdminSystemMonitoringView(APIView):
    """Admin-only platform monitoring for uploads, ETL runs, ML runs, and data sources."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        recent_etl = list(
            DataProcessingRun.objects.select_related('dataset', 'triggered_by')
            .order_by('-started_at')[:10]
            .values(
                'id',
                'dataset__name',
                'triggered_by__username',
                'status',
                'rows_processed',
                'rows_dropped',
                'started_at',
            )
        )
        recent_ml = list(
            AIAnalytics.objects.select_related('dataset', 'triggered_by')
            .order_by('-executed_at')[:10]
            .values(
                'id',
                'dataset__name',
                'triggered_by__username',
                'analysis_type',
                'model_name',
                'executed_at',
            )
        )
        return Response(
            {
                'users': {
                    'total': User.objects.count(),
                    'active': User.objects.filter(is_active=True).count(),
                },
                'data_sources': {
                    'total': DataSource.objects.count(),
                    'active': DataSource.objects.filter(connection_status=DataSource.STATUS_ACTIVE).count(),
                },
                'datasets': {
                    'total': Dataset.objects.count(),
                    'completed': Dataset.objects.filter(processing_status=Dataset.STATUS_COMPLETED).count(),
                    'failed': Dataset.objects.filter(processing_status=Dataset.STATUS_FAILED).count(),
                },
                'etl_runs': {
                    'total': DataProcessingRun.objects.count(),
                    'success': DataProcessingRun.objects.filter(status=DataProcessingRun.STATUS_SUCCESS).count(),
                    'failed': DataProcessingRun.objects.filter(status=DataProcessingRun.STATUS_FAILED).count(),
                    'recent': recent_etl,
                },
                'ml_runs': {
                    'total': AIAnalytics.objects.count(),
                    'recent': recent_ml,
                },
            },
            status=status.HTTP_200_OK,
        )
