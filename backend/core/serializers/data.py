from rest_framework import serializers

from core.models import DataProcessingRun, Dataset, DataSource


class DataSourceSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = DataSource
        fields = [
            'id',
            'name',
            'source_type',
            'connection_metadata',
            'owner',
            'owner_username',
            'connection_status',
            'last_synced_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'owner', 'owner_username', 'connection_status', 'last_synced_at', 'created_at', 'updated_at']


class DataProcessingRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataProcessingRun
        fields = [
            'id',
            'dataset',
            'triggered_by',
            'status',
            'rows_processed',
            'rows_dropped',
            'cleaning_summary',
            'error_message',
            'started_at',
            'completed_at',
        ]
        read_only_fields = fields


class DatasetSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Dataset
        fields = [
            'id',
            'name',
            'data_source',
            'owner',
            'owner_username',
            'raw_file_path',
            'processed_file_path',
            'file_format',
            'file_size_bytes',
            'row_count',
            'column_count',
            'schema_metadata',
            'processing_status',
            'uploaded_at',
            'updated_at',
        ]
        read_only_fields = fields


class DatasetUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    data_source = serializers.PrimaryKeyRelatedField(
        queryset=DataSource.objects.all(),
        required=False,
        allow_null=True,
    )

    ALLOWED_EXTENSIONS = {'.csv', '.xlsx', '.xls'}
    MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB

    def validate_file(self, value):
        import os

        ext = os.path.splitext(value.name)[1].lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError(
                f'Unsupported file extension "{ext}". Allowed: {", ".join(sorted(self.ALLOWED_EXTENSIONS))}.'
            )
        if value.size > self.MAX_FILE_SIZE_BYTES:
            raise serializers.ValidationError('File size exceeds the 25 MB limit.')
        if value.size == 0:
            raise serializers.ValidationError('Uploaded file is empty.')
        return value
