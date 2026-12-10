from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Dataset
from core.permissions import get_user_role_code
from core.models import Role
from core.serializers import AIAnalyticsSerializer, AIRecommendationSerializer
from core.services import (
    answer_dataset_question,
    execute_anomaly_detection_for_dataset,
    execute_forecast_for_dataset,
    execute_recommendations_for_dataset,
    execute_root_cause_for_dataset,
)
from core.views.analytics import _get_authorized_dataset


class RunForecastView(APIView):
    """Train and run sales or revenue forecasting on an authorized dataset."""

    permission_classes = [IsAuthenticated]

    def post(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        target_metric = request.data.get('target_metric', 'revenue')
        freq = request.data.get('freq', 'D')
        try:
            horizon = min(max(int(request.data.get('horizon', 14)), 1), 90)
        except (TypeError, ValueError):
            return Response(
                {'error': 'Invalid horizon parameter.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            record = execute_forecast_for_dataset(
                dataset, request.user, target_metric=target_metric, freq=freq, horizon=horizon
            )
        except (ValueError, FileNotFoundError) as exc:
            return Response({'error': str(exc), 'status_code': 400}, status=status.HTTP_400_BAD_REQUEST)

        return Response(AIAnalyticsSerializer(record).data, status=status.HTTP_201_CREATED)


class RunAnomalyDetectionView(APIView):
    """Run anomaly detection on an authorized dataset and trigger alerts for severe findings."""

    permission_classes = [IsAuthenticated]

    def post(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            record = execute_anomaly_detection_for_dataset(dataset, request.user)
        except (ValueError, FileNotFoundError) as exc:
            return Response({'error': str(exc), 'status_code': 400}, status=status.HTTP_400_BAD_REQUEST)
        return Response(AIAnalyticsSerializer(record).data, status=status.HTTP_201_CREATED)


class RunRootCauseView(APIView):
    """Run root cause attribution analysis on an authorized dataset."""

    permission_classes = [IsAuthenticated]

    def post(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            record = execute_root_cause_for_dataset(dataset, request.user)
        except (ValueError, FileNotFoundError) as exc:
            return Response({'error': str(exc), 'status_code': 400}, status=status.HTTP_400_BAD_REQUEST)
        return Response(AIAnalyticsSerializer(record).data, status=status.HTTP_201_CREATED)


class RunRecommendationsView(APIView):
    """Generate and persist AI recommendations for an authorized dataset."""

    permission_classes = [IsAuthenticated]

    def post(self, request, dataset_id: int):
        dataset = _get_authorized_dataset(request.user, dataset_id)
        try:
            recs = execute_recommendations_for_dataset(dataset, request.user)
        except (ValueError, FileNotFoundError) as exc:
            return Response({'error': str(exc), 'status_code': 400}, status=status.HTTP_400_BAD_REQUEST)
        return Response(AIRecommendationSerializer(recs, many=True).data, status=status.HTTP_201_CREATED)


class AssistantChatView(APIView):
    """Permission-aware natural-language BI assistant grounded in authorized dataset analytics."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        question = str(request.data.get('question', '')).strip()
        if not question:
            return Response(
                {'error': 'Question cannot be empty.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dataset_id = request.data.get('dataset_id')
        if dataset_id:
            dataset = _get_authorized_dataset(request.user, int(dataset_id))
        else:
            qs = (
                Dataset.objects.all()
                if get_user_role_code(request.user) == Role.ADMIN
                else Dataset.objects.filter(owner=request.user)
            )
            dataset = qs.first()
            if not dataset:
                return Response(
                    {
                        'answer': 'No authorized dataset is available yet. Upload a dataset in Data Management first.',
                        'provider': 'grounded_analytics_engine',
                        'grounded': True,
                    },
                    status=status.HTTP_200_OK,
                )

        history = request.data.get('history')
        try:
            result = answer_dataset_question(
                dataset,
                question,
                history=history if isinstance(history, list) else None,
            )
        except FileNotFoundError as exc:
            return Response({'error': str(exc), 'status_code': 404}, status=status.HTTP_404_NOT_FOUND)

        return Response(result, status=status.HTTP_200_OK)
