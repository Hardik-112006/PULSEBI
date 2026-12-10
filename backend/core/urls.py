from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from core.views import (
    AIRecommendationViewSet,
    AdminSystemMonitoringView,
    AlertViewSet,
    AnomalyResultsView,
    AuditLogViewSet,
    BusinessPerformanceView,
    ChangePasswordView,
    DashboardViewSet,
    DashboardWidgetViewSet,
    DataSourceViewSet,
    DatasetKPIView,
    DatasetStaticChartView,
    DatasetViewSet,
    LoginView,
    LogoutView,
    PredictionsView,
    ProfileView,
    QuarterlyAnalyticsView,
    RegisterView,
    ReportViewSet,
    RoleListView,
    RoleManagementViewSet,
    RunAnomalyDetectionView,
    RunForecastView,
    RunRecommendationsView,
    RunRootCauseView,
    TrendAnalysisView,
    UserManagementViewSet,
    AssistantChatView,
    health_check,
)

router = DefaultRouter()
router.register(r'admin/users', UserManagementViewSet, basename='admin-users')
router.register(r'admin/roles', RoleManagementViewSet, basename='admin-roles')
router.register(r'data-sources', DataSourceViewSet, basename='data-sources')
router.register(r'datasets', DatasetViewSet, basename='datasets')
router.register(r'dashboards', DashboardViewSet, basename='dashboards')
router.register(r'dashboard-widgets', DashboardWidgetViewSet, basename='dashboard-widgets')
router.register(r'recommendations', AIRecommendationViewSet, basename='recommendations')
router.register(r'reports', ReportViewSet, basename='reports')
router.register(r'alerts', AlertViewSet, basename='alerts')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-logs')

urlpatterns = [
    path('health/', health_check, name='health-check'),
    # Authentication & Profile
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('auth/profile/', ProfileView.as_view(), name='auth-profile'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),
    path('auth/roles/', RoleListView.as_view(), name='auth-roles'),
    path('admin/monitoring/', AdminSystemMonitoringView.as_view(), name='admin-monitoring'),
    # Analytics & BI KPIs
    path('analytics/datasets/<int:dataset_id>/kpis/', DatasetKPIView.as_view(), name='dataset-kpis'),
    path('analytics/datasets/<int:dataset_id>/performance/', BusinessPerformanceView.as_view(), name='dataset-performance'),
    path('analytics/datasets/<int:dataset_id>/quarterly/', QuarterlyAnalyticsView.as_view(), name='dataset-quarterly'),
    path('analytics/datasets/<int:dataset_id>/chart/', DatasetStaticChartView.as_view(), name='dataset-chart'),
    path('analytics/datasets/<int:dataset_id>/trends/', TrendAnalysisView.as_view(), name='dataset-trends'),
    path('analytics/datasets/<int:dataset_id>/anomalies/', AnomalyResultsView.as_view(), name='dataset-anomalies'),
    path('analytics/datasets/<int:dataset_id>/predictions/', PredictionsView.as_view(), name='dataset-predictions'),
    # ML Execution & Grounded AI Assistant
    path('ml/datasets/<int:dataset_id>/forecast/', RunForecastView.as_view(), name='ml-forecast'),
    path('ml/datasets/<int:dataset_id>/anomalies/', RunAnomalyDetectionView.as_view(), name='ml-anomalies'),
    path('ml/datasets/<int:dataset_id>/root-cause/', RunRootCauseView.as_view(), name='ml-root-cause'),
    path('ml/datasets/<int:dataset_id>/recommendations/', RunRecommendationsView.as_view(), name='ml-recommendations'),
    path('assistant/chat/', AssistantChatView.as_view(), name='assistant-chat'),
    path('', include(router.urls)),
]
