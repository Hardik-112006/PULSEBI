from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit_event
from core.models import AIAnalytics, AIRecommendation, AuditLog, Dashboard, DashboardWidget, Dataset, Role
from core.permissions import IsOwnerOrAdmin, get_user_role_code
from core.serializers import (
    AIAnalyticsSerializer,
    AIRecommendationSerializer,
    DashboardSerializer,
    DashboardWidgetSerializer,
)
from core.services import compute_dataset_kpis, compute_trend_summary


def _get_authorized_dataset(user, dataset_id: int) -> Dataset:
    qs = Dataset.objects.all() if get_user_role_code(user) == Role.ADMIN else Dataset.objects.filter(owner=user)
    return get_object_or_404(qs, pk=dataset_id)


class DashboardViewSet(viewsets.ModelViewSet):
    """Manage user BI dashboards."""

    serializer_class = DashboardSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        user = self.request.user
        if get_user_role_code(user) == Role.ADMIN:
            return Dashboard.objects.prefetch_related('widgets').select_related('owner').all()
        return Dashboard.objects.prefetch_related('widgets').select_related('owner').filter(owner=user)

    def perform_create(self, serializer):
        dashboard = serializer.save(owner=self.request.user)
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_CREATE,
            'Dashboard',
            entity_id=str(dashboard.id),
            metadata={'title': dashboard.title},
            request=self.request,
        )


class DashboardWidgetViewSet(viewsets.ModelViewSet):
    """Manage dashboard widget configurations."""

    serializer_class = DashboardWidgetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if get_user_role_code(user) == Role.ADMIN:
            return DashboardWidget.objects.select_related('dashboard', 'dataset').all()
        return DashboardWidget.objects.select_related('dashboard', 'dataset').filter(dashboard__owner=user)

    def perform_create(self, serializer):
        dashboard = serializer.validated_data['dashboard']
        if dashboard.owner_id != self.request.user.id and get_user_role_code(self.request.user) != Role.ADMIN:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied('You do not own the target dashboard.')
        serializer.save()


class DatasetKPIView(APIView):
    """Compute KPI summary, product performance, and category breakdown from real dataset columns."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            payload = compute_dataset_kpis(
                dataset,
                start_date=request.query_params.get('start_date'),
                end_date=request.query_params.get('end_date'),
                category=request.query_params.get('category'),
                product=request.query_params.get('product'),
            )
        except FileNotFoundError as exc:
            return Response({'error': str(exc), 'status_code': 404}, status=status.HTTP_404_NOT_FOUND)
        except Exception as exc:
            return Response(
                {'error': 'Failed to compute KPIs.', 'details': str(exc), 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(payload, status=status.HTTP_200_OK)


class BusinessPerformanceView(APIView):
    """Return product and category performance breakdown for a dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            payload = compute_dataset_kpis(
                dataset,
                start_date=request.query_params.get('start_date'),
                end_date=request.query_params.get('end_date'),
                category=request.query_params.get('category'),
                product=request.query_params.get('product'),
            )
        except FileNotFoundError as exc:
            return Response({'error': str(exc), 'status_code': 404}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                'dataset_id': dataset.id,
                'applied_filters': payload['applied_filters'],
                'product_performance': payload['product_performance'],
                'category_breakdown': payload['category_breakdown'],
                'monthly_performance': payload['monthly_performance'],
            },
            status=status.HTTP_200_OK,
        )


class TrendAnalysisView(APIView):
    """Return historical trend direction and growth rate for a dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            payload = compute_trend_summary(dataset)
        except FileNotFoundError as exc:
            return Response({'error': str(exc), 'status_code': 404}, status=status.HTTP_404_NOT_FOUND)
        return Response(payload, status=status.HTTP_200_OK)


class AnomalyResultsView(APIView):
    """Retrieve executed anomaly detection results for an authorized dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        runs = AIAnalytics.objects.filter(
            dataset=dataset,
            analysis_type=AIAnalytics.TYPE_ANOMALY_DETECTION,
        )
        return Response(
            {
                'dataset_id': dataset.id,
                'count': runs.count(),
                'results': AIAnalyticsSerializer(runs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class PredictionsView(APIView):
    """Retrieve executed ML forecast predictions (kept distinct from historical actuals)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        runs = AIAnalytics.objects.filter(
            dataset=dataset,
            analysis_type__in=[
                AIAnalytics.TYPE_SALES_FORECAST,
                AIAnalytics.TYPE_REVENUE_FORECAST,
            ],
        )
        return Response(
            {
                'dataset_id': dataset.id,
                'is_prediction': True,
                'count': runs.count(),
                'predictions': AIAnalyticsSerializer(runs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class AIRecommendationViewSet(viewsets.ModelViewSet):
    """List and update status of AI-generated business recommendations."""

    serializer_class = AIRecommendationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        qs = AIRecommendation.objects.select_related('analysis', 'analysis__dataset')
        if get_user_role_code(user) == Role.ADMIN:
            return qs
        return qs.filter(analysis__dataset__owner=user)
