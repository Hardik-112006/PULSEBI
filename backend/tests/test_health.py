import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_check_returns_ok(client):
    """Verify the /api/health/ endpoint returns 200 OK and expected payload."""
    url = reverse('health-check')
    response = client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'ok'
    assert data['database'] == 'connected'
    assert data['service'] == 'AI-Driven Business Intelligence Dashboard API'
    assert data['version'] == '0.1.0'
    assert 'timestamp' in data
