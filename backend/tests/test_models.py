from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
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


@pytest.mark.django_db
def test_seed_db_is_idempotent_and_populates_all_entities():
    """Running seed_db twice should succeed without duplicating records."""
    call_command('seed_db')
    call_command('seed_db')

    assert Role.objects.count() == 3
    assert User.objects.count() == 3
    assert DataSource.objects.count() == 1
    assert Dataset.objects.count() == 1
    assert DataProcessingRun.objects.count() == 1
    assert Dashboard.objects.count() == 1
    assert DashboardWidget.objects.count() == 1
    assert AIAnalytics.objects.count() == 1
    assert AIRecommendation.objects.count() == 1
    assert Report.objects.count() == 1
    assert Alert.objects.count() == 1
    assert AuditLog.objects.count() == 1


@pytest.mark.django_db
def test_uniqueness_and_protect_deletion_constraints():
    """Verify uniqueness constraints and PROTECT deletion rules."""
    role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    user = User.objects.create_user(
        username='tester',
        email='tester@example.com',
        password='StrongPassword!1',
        role=role,
    )

    DataSource.objects.create(
        name='Sales Feed',
        source_type=DataSource.TYPE_CSV,
        owner=user,
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            DataSource.objects.create(
                name='Sales Feed',
                source_type=DataSource.TYPE_CSV,
                owner=user,
            )

    # Deleting a Role referenced by a User must be blocked by PROTECT
    with pytest.raises(ProtectedError):
        role.delete()


@pytest.mark.django_db
def test_model_validation_rules():
    """Verify custom clean() validation on DataProcessingRun and Alert."""
    role = Role.objects.create(code=Role.ADMIN, name='Admin')
    user = User.objects.create_user(
        username='validator_user',
        email='val@example.com',
        password='StrongPassword!1',
        role=role,
    )
    dataset = Dataset.objects.create(
        name='Test Dataset',
        owner=user,
        raw_file_path='datasets/raw/test.csv',
    )

    now = timezone.now()
    bad_run = DataProcessingRun(
        dataset=dataset,
        started_at=now,
        completed_at=now - timedelta(minutes=5),
    )
    with pytest.raises(ValidationError):
        bad_run.full_clean()

    bad_alert = Alert(
        recipient=user,
        alert_type=Alert.TYPE_SYSTEM,
        severity=Alert.SEVERITY_INFO,
        message='Test alert',
        is_read=False,
        read_at=now,
    )
    with pytest.raises(ValidationError):
        bad_alert.full_clean()
