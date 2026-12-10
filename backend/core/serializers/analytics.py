from rest_framework import serializers

from core.models import AIAnalytics, AIRecommendation, Dashboard, DashboardWidget


class DashboardWidgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = DashboardWidget
        fields = [
            'id',
            'dashboard',
            'dataset',
            'title',
            'widget_type',
            'configuration',
            'display_order',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DashboardSerializer(serializers.ModelSerializer):
    widgets = DashboardWidgetSerializer(many=True, read_only=True)
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Dashboard
        fields = [
            'id',
            'owner',
            'owner_username',
            'title',
            'description',
            'is_default',
            'widgets',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'owner', 'owner_username', 'created_at', 'updated_at']


class AIAnalyticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIAnalytics
        fields = [
            'id',
            'dataset',
            'triggered_by',
            'analysis_type',
            'model_name',
            'model_version',
            'metrics',
            'results',
            'executed_at',
        ]
        read_only_fields = fields


class AIRecommendationSerializer(serializers.ModelSerializer):
    analysis_type = serializers.CharField(source='analysis.analysis_type', read_only=True)
    dataset_id = serializers.IntegerField(source='analysis.dataset_id', read_only=True)

    class Meta:
        model = AIRecommendation
        fields = [
            'id',
            'analysis',
            'analysis_type',
            'dataset_id',
            'title',
            'recommendation_text',
            'priority',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'analysis',
            'analysis_type',
            'dataset_id',
            'title',
            'recommendation_text',
            'priority',
            'created_at',
            'updated_at',
        ]
