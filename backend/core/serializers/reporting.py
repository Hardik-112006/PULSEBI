from rest_framework import serializers

from core.models import Alert, AuditLog, Dataset, Report


class ReportSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Report
        fields = [
            'id',
            'owner',
            'owner_username',
            'dataset',
            'title',
            'report_type',
            'file_path',
            'file_format',
            'created_at',
        ]
        read_only_fields = fields


class ReportGenerateSerializer(serializers.Serializer):
    dataset = serializers.PrimaryKeyRelatedField(queryset=Dataset.objects.all())
    title = serializers.CharField(max_length=200)
    report_type = serializers.ChoiceField(
        choices=Report.REPORT_TYPE_CHOICES,
        default=Report.TYPE_KPI,
    )
    file_format = serializers.ChoiceField(
        choices=[Report.FORMAT_JSON, Report.FORMAT_CSV, Report.FORMAT_EXCEL],
        default=Report.FORMAT_CSV,
    )


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = [
            'id',
            'recipient',
            'dataset',
            'alert_type',
            'severity',
            'message',
            'is_read',
            'created_at',
            'read_at',
        ]
        read_only_fields = [
            'id',
            'recipient',
            'dataset',
            'alert_type',
            'severity',
            'message',
            'created_at',
            'read_at',
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, default='system')

    class Meta:
        model = AuditLog
        fields = [
            'id',
            'user',
            'username',
            'action',
            'entity',
            'entity_id',
            'metadata',
            'ip_address',
            'timestamp',
        ]
        read_only_fields = fields
