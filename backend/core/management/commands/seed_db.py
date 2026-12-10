import os

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import (
    AIAnalytics,
    AIRecommendation,
    Alert,
    AuditLog,
    Dashboard,
    DashboardWidget,
    DataProcessingRun,
    Dataset,
    DataSource,
    Report,
    Role,
    User,
)


class Command(BaseCommand):
    help = 'Seed development roles, users, and sample BI entities (idempotent).'

    @transaction.atomic
    def handle(self, *args, **options):
        dev_password = os.getenv('SEED_USER_PASSWORD', 'DevSeedPass!2026')

        roles_data = [
            (
                Role.ADMIN,
                'Admin',
                'Full system administration, user/role management, and audit monitoring.',
                {'manage_users': True, 'manage_sources': True, 'view_audit_logs': True},
            ),
            (
                Role.BUSINESS_MANAGER,
                'Business Manager',
                'View dashboards, KPIs, predictions, AI recommendations, and reports.',
                {'view_dashboards': True, 'view_predictions': True, 'generate_reports': True},
            ),
            (
                Role.DATA_ANALYST,
                'Data Analyst',
                'Upload datasets, configure ETL processing, and run ML analytics.',
                {'upload_datasets': True, 'run_etl': True, 'run_ml': True},
            ),
        ]

        roles = {}
        for code, name, desc, perms in roles_data:
            role, _ = Role.objects.get_or_create(
                code=code,
                defaults={'name': name, 'description': desc, 'permissions': perms},
            )
            roles[code] = role

        users_spec = [
            ('admin_user', 'admin@aibi.local', roles[Role.ADMIN], True, 'Platform Admin'),
            ('manager_user', 'manager@aibi.local', roles[Role.BUSINESS_MANAGER], False, 'VP Operations'),
            ('analyst_user', 'analyst@aibi.local', roles[Role.DATA_ANALYST], False, 'Senior Data Analyst'),
        ]

        users = {}
        for username, email, role, is_staff, job_title in users_spec:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'role': role,
                    'is_staff': is_staff,
                    'is_superuser': is_staff,
                    'job_title': job_title,
                    'last_activity_at': timezone.now(),
                },
            )
            if created:
                user.set_password(dev_password)
                user.save()
            users[username] = user

        analyst = users['analyst_user']
        manager = users['manager_user']

        source, _ = DataSource.objects.get_or_create(
            owner=analyst,
            name='Retail Sales CSV Feed',
            defaults={
                'source_type': DataSource.TYPE_CSV,
                'connection_metadata': {'delimiter': ',', 'encoding': 'utf-8'},
                'connection_status': DataSource.STATUS_ACTIVE,
                'last_synced_at': timezone.now(),
            },
        )

        dataset, _ = Dataset.objects.get_or_create(
            owner=analyst,
            name='Quarterly Retail Transactions',
            defaults={
                'data_source': source,
                'raw_file_path': 'datasets/raw/quarterly_retail_sample.csv',
                'processed_file_path': 'datasets/processed/quarterly_retail_clean.csv',
                'file_format': Dataset.FORMAT_CSV,
                'file_size_bytes': 204800,
                'row_count': 1500,
                'column_count': 8,
                'schema_metadata': {
                    'order_date': 'datetime',
                    'product': 'string',
                    'category': 'string',
                    'revenue': 'float',
                    'quantity': 'integer',
                },
                'processing_status': Dataset.STATUS_COMPLETED,
            },
        )

        if not dataset.processing_runs.exists():
            DataProcessingRun.objects.create(
                dataset=dataset,
                triggered_by=analyst,
                status=DataProcessingRun.STATUS_SUCCESS,
                rows_processed=1500,
                rows_dropped=12,
                cleaning_summary={'duplicates_removed': 8, 'nulls_imputed': 4},
                started_at=timezone.now(),
                completed_at=timezone.now(),
            )

        dashboard, _ = Dashboard.objects.get_or_create(
            owner=manager,
            title='Executive Sales Overview',
            defaults={
                'description': 'Primary KPI and forecasting workspace for leadership.',
                'is_default': True,
            },
        )

        DashboardWidget.objects.get_or_create(
            dashboard=dashboard,
            title='Monthly Revenue Trend',
            defaults={
                'dataset': dataset,
                'widget_type': DashboardWidget.TYPE_LINE_CHART,
                'configuration': {'x_axis': 'order_date', 'y_axis': 'revenue'},
                'display_order': 1,
            },
        )

        analysis, _ = AIAnalytics.objects.get_or_create(
            dataset=dataset,
            analysis_type=AIAnalytics.TYPE_SALES_FORECAST,
            model_name='LinearRegressionBaseline',
            defaults={
                'triggered_by': analyst,
                'model_version': '1.0.0',
                'metrics': {'MAE': 142.5, 'RMSE': 198.2, 'R2': 0.87},
                'results': {'horizon_days': 30, 'trend': 'upward'},
            },
        )

        AIRecommendation.objects.get_or_create(
            analysis=analysis,
            title='Increase inventory for top-performing Q4 SKU category',
            defaults={
                'recommendation_text': 'Forecast indicates sustained 12% demand growth over the next 30 days.',
                'priority': AIRecommendation.PRIORITY_HIGH,
                'status': AIRecommendation.STATUS_NEW,
            },
        )

        Report.objects.get_or_create(
            owner=manager,
            title='Q4 Executive KPI Summary',
            defaults={
                'dataset': dataset,
                'report_type': Report.TYPE_EXECUTIVE,
                'file_format': Report.FORMAT_PDF,
                'file_path': 'reports/q4_executive_summary.pdf',
            },
        )

        if not Alert.objects.filter(recipient=manager).exists():
            Alert.objects.create(
                recipient=manager,
                dataset=dataset,
                alert_type=Alert.TYPE_ANOMALY,
                severity=Alert.SEVERITY_WARNING,
                message='Unusual 18% revenue spike detected in Electronics category.',
                is_read=False,
            )

        if not AuditLog.objects.filter(user=analyst, entity='Dataset').exists():
            AuditLog.objects.create(
                user=analyst,
                action=AuditLog.ACTION_UPLOAD,
                entity='Dataset',
                entity_id=str(dataset.id),
                metadata={'dataset_name': dataset.name},
            )

        self.stdout.write(self.style.SUCCESS('Development seed data verified/created successfully.'))
