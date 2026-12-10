import io

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from core.models import Dataset
from core.services.analytics_service import compute_dataset_kpis, compute_quarterly_analytics


def render_dataset_chart_png(dataset: Dataset, chart_type: str = 'monthly') -> bytes:
    """Render a clean static Matplotlib PNG chart for downloadable reports."""
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=120)

    if chart_type == 'quarterly':
        q_data = compute_quarterly_analytics(dataset)
        periods = [q['period'] for q in q_data['quarters']]
        revenues = [q['total_revenue'] or 0.0 for q in q_data['quarters']]
        if periods:
            ax.bar(periods, revenues, color='#4f46e5')
            ax.set_title(f'{dataset.name} — Quarterly Revenue')
            ax.set_ylabel('Revenue')
        else:
            ax.text(0.5, 0.5, 'No dated quarterly data available', ha='center', va='center')
    else:
        kpi_data = compute_dataset_kpis(dataset)
        periods = [m['period'] for m in kpi_data['monthly_performance']]
        revenues = [m['revenue'] for m in kpi_data['monthly_performance']]
        if periods:
            ax.plot(periods, revenues, marker='o', color='#4f46e5', linewidth=2)
            ax.set_title(f'{dataset.name} — Monthly Revenue Trend')
            ax.set_ylabel('Revenue')
            plt.xticks(rotation=30, ha='right')
        else:
            ax.text(0.5, 0.5, 'No dated monthly data available', ha='center', va='center')

    ax.grid(axis='y', linestyle='--', alpha=0.4)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    plt.close(fig)
    buf.seek(0)
    return buf.read()
