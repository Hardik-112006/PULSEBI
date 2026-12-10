from ml_engine.models.assistant import answer_business_question
from ml_engine.models.recommendations import generate_recommendations


def test_recommendations_and_grounded_assistant():
    kpis = {
        'total_revenue': 5000.0,
        'total_orders': 10,
        'average_order_value': 500.0,
    }
    product_performance = [
        {'product': 'Laptop Pro', 'revenue': 3500.0},
        {'product': 'USB Hub', 'revenue': 150.0},
    ]
    trends = {'trend_direction': 'decreasing', 'growth_rate_pct': -20.0, 'periods': [{}, {}]}
    root_cause = {
        'period_comparison': {'revenue_delta': -1000.0, 'revenue_change_pct': -20.0},
        'contributing_factors': [
            {
                'dimension': 'category',
                'segment': 'Electronics',
                'previous_revenue': 3000.0,
                'current_revenue': 2000.0,
                'revenue_delta': -1000.0,
            }
        ],
    }

    recs = generate_recommendations(
        kpis={'product_performance': product_performance},
        trends=trends,
        root_cause=root_cause,
    )
    assert len(recs) >= 2
    assert recs[0]['priority'] == 'HIGH'

    ctx = {
        'dataset_name': 'Q1 Sales',
        'kpis': kpis,
        'product_performance': product_performance,
        'root_cause': root_cause,
        'recommendations': recs,
    }

    ans_top = answer_business_question('What are the top-selling products?', ctx)
    assert 'Laptop Pro' in ans_top['answer']
    assert ans_top['grounded'] is True

    ans_rc = answer_business_question('Why did revenue decrease?', ctx)
    assert 'Electronics' in ans_rc['answer']
    assert '-1000.0' in ans_rc['answer']

    ans_pred = answer_business_question("Predict next month's sales.", ctx)
    assert 'No ML forecast has been executed yet' in ans_pred['answer']
