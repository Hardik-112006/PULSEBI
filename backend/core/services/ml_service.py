from typing import Any

from django.db import transaction
from django.utils import timezone

from core.audit import log_audit_event
from core.models import AIAnalytics, AIRecommendation, Alert, AuditLog, Dataset, Role, User
from core.services.analytics_service import compute_dataset_kpis, load_dataset_dataframe
from ml_engine.models import (
    analyze_root_cause,
    analyze_trends,
    answer_business_question,
    detect_anomalies,
    generate_recommendations,
    run_forecast,
)


@transaction.atomic
def execute_forecast_for_dataset(
    dataset: Dataset,
    user,
    target_metric: str = 'revenue',
    freq: str = 'D',
    horizon: int = 14,
) -> AIAnalytics:
    df = load_dataset_dataframe(dataset)
    result = run_forecast(df, target_metric=target_metric, freq=freq, horizon=horizon)

    analysis_type = (
        AIAnalytics.TYPE_SALES_FORECAST
        if target_metric == 'sales'
        else AIAnalytics.TYPE_REVENUE_FORECAST
    )
    record, _ = AIAnalytics.objects.update_or_create(
        dataset=dataset,
        analysis_type=analysis_type,
        defaults={
            'triggered_by': user,
            'model_name': result['selected_model'],
            'model_version': '1.0.0',
            'metrics': result['metrics'],
            'results': result,
            'executed_at': timezone.now(),
        },
    )
    log_audit_event(
        user,
        AuditLog.ACTION_ANALYTICS_RUN,
        'AIAnalytics',
        entity_id=str(record.id),
        metadata={'analysis_type': analysis_type, 'model': result['selected_model']},
    )
    return record


@transaction.atomic
def execute_anomaly_detection_for_dataset(dataset: Dataset, user) -> AIAnalytics:
    df = load_dataset_dataframe(dataset)
    result = detect_anomalies(df)

    record, _ = AIAnalytics.objects.update_or_create(
        dataset=dataset,
        analysis_type=AIAnalytics.TYPE_ANOMALY_DETECTION,
        defaults={
            'triggered_by': user,
            'model_name': result['model_name'],
            'model_version': '1.0.0',
            'metrics': {'anomaly_count': result['anomaly_count']},
            'results': result,
            'executed_at': timezone.now(),
        },
    )

    for anomaly in result['anomalies']:
        if anomaly.get('severity') in ('HIGH', 'CRITICAL'):
            recipients = {dataset.owner}
            managers = User.objects.filter(role__code=Role.BUSINESS_MANAGER, is_active=True)
            for mgr in managers:
                recipients.add(mgr)
            for recipient in recipients:
                already_unread = Alert.objects.filter(
                    recipient=recipient,
                    dataset=dataset,
                    alert_type=Alert.TYPE_ANOMALY,
                    message=anomaly['explanation'],
                    is_read=False,
                ).exists()
                if not already_unread:
                    Alert.objects.create(
                        recipient=recipient,
                        dataset=dataset,
                        alert_type=Alert.TYPE_ANOMALY,
                        severity=anomaly['severity'],
                        message=anomaly['explanation'],
                    )

    log_audit_event(
        user,
        AuditLog.ACTION_ANALYTICS_RUN,
        'AIAnalytics',
        entity_id=str(record.id),
        metadata={'analysis_type': AIAnalytics.TYPE_ANOMALY_DETECTION, 'count': result['anomaly_count']},
    )
    return record


@transaction.atomic
def execute_root_cause_for_dataset(dataset: Dataset, user) -> AIAnalytics:
    df = load_dataset_dataframe(dataset)
    result = analyze_root_cause(df)

    record, _ = AIAnalytics.objects.update_or_create(
        dataset=dataset,
        analysis_type=AIAnalytics.TYPE_ROOT_CAUSE,
        defaults={
            'triggered_by': user,
            'model_name': 'PeriodSegmentAttribution',
            'model_version': '1.0.0',
            'metrics': {},
            'results': result,
            'executed_at': timezone.now(),
        },
    )
    log_audit_event(
        user,
        AuditLog.ACTION_ANALYTICS_RUN,
        'AIAnalytics',
        entity_id=str(record.id),
        metadata={'analysis_type': AIAnalytics.TYPE_ROOT_CAUSE},
    )
    return record


@transaction.atomic
def execute_recommendations_for_dataset(dataset: Dataset, user) -> list[AIRecommendation]:
    df = load_dataset_dataframe(dataset)
    kpis = compute_dataset_kpis(dataset)
    trends = analyze_trends(df, freq='M')
    anomalies = detect_anomalies(df)
    root_cause = analyze_root_cause(df)

    recs_payload = generate_recommendations(
        kpis=kpis,
        trends=trends,
        anomalies=anomalies,
        root_cause=root_cause,
    )

    trend_run, _ = AIAnalytics.objects.update_or_create(
        dataset=dataset,
        analysis_type=AIAnalytics.TYPE_TREND_ANALYSIS,
        defaults={
            'triggered_by': user,
            'model_name': 'LinearSlopeAndSegmentEngine',
            'model_version': '1.0.0',
            'metrics': {'growth_rate_pct': trends.get('growth_rate_pct') or 0.0},
            'results': {'trends': trends, 'root_cause': root_cause},
            'executed_at': timezone.now(),
        },
    )

    active_titles: list[str] = []
    updated_recs: list[AIRecommendation] = []
    for item in recs_payload:
        body = (
            f"Problem: {item['problem_identified']} "
            f"Evidence: {item['supporting_evidence']} "
            f"Action: {item['suggested_action']}"
        )
        if item.get('expected_impact'):
            body += f" Expected Impact: {item['expected_impact']}"

        rec, _ = AIRecommendation.objects.update_or_create(
            analysis=trend_run,
            title=item['title'],
            defaults={
                'recommendation_text': body,
                'priority': item['priority'],
            },
        )
        active_titles.append(item['title'])
        updated_recs.append(rec)

    # Remove stale recommendations from previous runs of this same analysis that no longer apply
    AIRecommendation.objects.filter(analysis=trend_run).exclude(title__in=active_titles).delete()

    return updated_recs


def answer_dataset_question(
    dataset: Dataset,
    question: str,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    df = load_dataset_dataframe(dataset)
    kpis = compute_dataset_kpis(dataset)
    anomalies = detect_anomalies(df)
    root_cause = analyze_root_cause(df)

    latest_forecast_run = (
        AIAnalytics.objects.filter(
            dataset=dataset,
            analysis_type__in=[AIAnalytics.TYPE_SALES_FORECAST, AIAnalytics.TYPE_REVENUE_FORECAST],
        )
        .order_by('-executed_at')
        .first()
    )

    recs_qs = AIRecommendation.objects.filter(analysis__dataset=dataset).order_by('-created_at')[:5]
    recs_list = [
        {
            'title': r.title,
            'priority': r.priority,
            'suggested_action': r.recommendation_text,
        }
        for r in recs_qs
    ]

    context = {
        'dataset_name': dataset.name,
        'kpis': kpis['kpis'],
        'product_performance': kpis['product_performance'],
        'category_breakdown': kpis['category_breakdown'],
        'anomalies': anomalies,
        'root_cause': root_cause,
        'latest_forecast': latest_forecast_run.results if latest_forecast_run else None,
        'recommendations': recs_list,
    }
    return answer_business_question(question, context, history=history)
