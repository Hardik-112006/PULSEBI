import json
import os
from typing import Any

import requests


def _grounded_fallback_answer(question: str, ctx: dict[str, Any]) -> str:
    """Answer user questions strictly from computed analytics context without inventing numbers."""
    q = question.lower()
    kpis = ctx.get('kpis', {})
    dataset_name = ctx.get('dataset_name', 'selected dataset')

    if any(word in q for word in ('predict', 'forecast', 'next month', 'future')):
        forecast = ctx.get('latest_forecast')
        if not forecast or not forecast.get('forecast'):
            return (
                f'No ML forecast has been executed yet for "{dataset_name}". '
                'Run Forecasting from the Forecasting page to generate validated predictions.'
            )
        pts = forecast['forecast']
        first_pt, last_pt = pts[0], pts[-1]
        return (
            f'Based on the {forecast.get("selected_model")} model '
            f'(RMSE: {forecast.get("metrics", {}).get("RMSE")}, MAE: {forecast.get("metrics", {}).get("MAE")}), '
            f'predicted {forecast.get("target_metric")} for "{dataset_name}" ranges from '
            f'{first_pt["value"]} ({first_pt["period"]}) to {last_pt["value"]} ({last_pt["period"]}) '
            f'over the {forecast.get("horizon")}-period horizon.'
        )

    if any(word in q for word in ('why', 'decrease', 'drop', 'decline', 'root cause')):
        rc = ctx.get('root_cause')
        if not rc or not rc.get('contributing_factors'):
            return (
                f'Root cause comparison has not been executed or lacks sufficient dated records for "{dataset_name}".'
            )
        comp = rc.get('period_comparison', {})
        top_factor = rc['contributing_factors'][0]
        return (
            f'Period revenue changed by {comp.get("revenue_delta")} ({comp.get("revenue_change_pct")}%). '
            f'The largest measurable contributing factor was {top_factor["dimension"]} '
            f'"{top_factor["segment"]}" (delta: {top_factor["revenue_delta"]}). '
            'Note: this reflects observed segment variance, not proven external causation.'
        )

    if any(word in q for word in ('top', 'best', 'highest', 'underperforming', 'product')):
        prods = ctx.get('product_performance', [])
        if not prods:
            return f'Product-level revenue data is not available in "{dataset_name}".'
        top = prods[0]
        bottom = prods[-1]
        return (
            f'In "{dataset_name}", the highest-revenue product is "{top["product"]}" '
            f'(${top["revenue"]:,.2f}), while the lowest in the ranked list is '
            f'"{bottom["product"]}" (${bottom["revenue"]:,.2f}).'
        )

    if any(word in q for word in ('recommend', 'improve', 'action', 'should')):
        recs = ctx.get('recommendations', [])
        if not recs:
            return f'No AI recommendations have been generated yet for "{dataset_name}".'
        lines = [f'- [{r["priority"]}] {r["title"]}: {r["suggested_action"]}' for r in recs[:3]]
        return f'Recommended actions for "{dataset_name}":\n' + '\n'.join(lines)

    if any(word in q for word in ('anomaly', 'unusual', 'spike')):
        anom = ctx.get('anomalies', {})
        if not anom or anom.get('anomaly_count', 0) == 0:
            return f'No anomalies were detected in "{dataset_name}".'
        first = anom['anomalies'][0]
        return f'Detected {anom["anomaly_count"]} anomaly(ies). Top finding: {first["explanation"]}'

    rev = kpis.get('total_revenue')
    orders = kpis.get('total_orders')
    aov = kpis.get('average_order_value')
    return (
        f'Summary for "{dataset_name}": Total Revenue = '
        f'{f"${rev:,.2f}" if rev is not None else "N/A"}, '
        f'Total Orders = {orders if orders is not None else "N/A"}, '
        f'Average Order Value = {f"${aov:,.2f}" if aov is not None else "N/A"}.'
    )


def answer_business_question(
    question: str,
    analytics_context: dict[str, Any],
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Answer natural-language BI questions grounded strictly in backend analytics."""
    api_key = os.getenv('LLM_API_KEY', '').strip()
    api_url = os.getenv('LLM_API_URL', 'https://api.openai.com/v1/chat/completions').strip()
    model_name = os.getenv('LLM_MODEL', 'gpt-4o-mini').strip()

    if api_key:
        system_prompt = (
            'You are an enterprise Business Intelligence assistant. '
            'Answer ONLY using the exact numbers and facts in the provided JSON analytics context. '
            'Never invent numbers, never extrapolate uncomputed metrics, and clearly distinguish '
            'historical actuals from ML predictions and correlation from causation.\n\n'
            f'ANALYTICS_CONTEXT:\n{json.dumps(analytics_context, default=str)}'
        )
        messages = [{'role': 'system', 'content': system_prompt}]
        for item in (history or [])[-6:]:
            if item.get('role') in ('user', 'assistant') and item.get('text'):
                messages.append({'role': item['role'], 'content': item['text']})
        messages.append({'role': 'user', 'content': question})

        try:
            resp = requests.post(
                api_url,
                headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
                json={'model': model_name, 'messages': messages, 'temperature': 0.1},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data['choices'][0]['message']['content']
                return {'answer': content, 'provider': 'llm_api', 'grounded': True}
        except Exception:
            pass

    return {
        'answer': _grounded_fallback_answer(question, analytics_context),
        'provider': 'grounded_analytics_engine',
        'grounded': True,
    }
