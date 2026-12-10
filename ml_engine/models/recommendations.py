from typing import Any


def generate_recommendations(
    kpis: dict[str, Any] | None = None,
    trends: dict[str, Any] | None = None,
    anomalies: dict[str, Any] | None = None,
    root_cause: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate actionable, evidence-backed business recommendations."""
    recommendations: list[dict[str, Any]] = []

    if trends and trends.get('trend_direction') == 'decreasing':
        growth = trends.get('growth_rate_pct')
        recommendations.append(
            {
                'title': 'Address declining revenue trend',
                'problem_identified': 'Overall revenue shows a decreasing trajectory across observed periods.',
                'supporting_evidence': (
                    f'Observed growth rate is {growth}% across {len(trends.get("periods", []))} periods.'
                    if growth is not None
                    else 'Negative linear slope observed across historical periods.'
                ),
                'suggested_action': 'Review pricing, promotional cadence, and customer retention in declining segments.',
                'priority': 'HIGH',
                'expected_impact': None,
            }
        )

    if root_cause and root_cause.get('contributing_factors'):
        negatives = [
            f for f in root_cause['contributing_factors'] if f.get('revenue_delta', 0) < 0
        ]
        if negatives:
            top_neg = negatives[0]
            recommendations.append(
                {
                    'title': f'Investigate decline in {top_neg["dimension"]}: {top_neg["segment"]}',
                    'problem_identified': (
                        f'{top_neg["dimension"].title()} "{top_neg["segment"]}" had the largest '
                        f'period-over-period revenue drop.'
                    ),
                    'supporting_evidence': (
                        f'Revenue changed from {top_neg["previous_revenue"]} to '
                        f'{top_neg["current_revenue"]} (delta: {top_neg["revenue_delta"]}).'
                    ),
                    'suggested_action': (
                        f'Audit demand drivers, stock availability, and conversion for '
                        f'{top_neg["segment"]}.'
                    ),
                    'priority': 'HIGH',
                    'expected_impact': (
                        f'Recovering 50% of this drop would restore ~'
                        f'{abs(top_neg["revenue_delta"]) * 0.5:.2f} in period revenue.'
                    ),
                }
            )

    if anomalies and anomalies.get('anomaly_count', 0) > 0:
        first_anom = anomalies['anomalies'][0]
        recommendations.append(
            {
                'title': f'Investigate {first_anom["anomaly_type"].replace("_", " ").lower()}',
                'problem_identified': first_anom['explanation'],
                'supporting_evidence': (
                    f'Detected {first_anom["detected_value"]} vs. baseline '
                    f'{first_anom["expected_value"]} on {first_anom["detection_date"]}.'
                ),
                'suggested_action': 'Verify transaction logs, bulk orders, or data ingestion integrity for that date.',
                'priority': 'CRITICAL' if first_anom.get('severity') == 'CRITICAL' else 'MEDIUM',
                'expected_impact': None,
            }
        )

    if kpis and kpis.get('product_performance'):
        top_prod = kpis['product_performance'][0]
        recommendations.append(
            {
                'title': f'Protect inventory & margin on top product: {top_prod["product"]}',
                'problem_identified': 'Revenue concentration relies heavily on top-performing SKUs.',
                'supporting_evidence': f'"{top_prod["product"]}" generated {top_prod["revenue"]} in revenue.',
                'suggested_action': 'Ensure safety stock levels and bundle cross-sell opportunities with slower SKUs.',
                'priority': 'MEDIUM',
                'expected_impact': None,
            }
        )

    return recommendations
