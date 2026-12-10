import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from core.models import Role, User


@pytest.mark.django_db
def test_admin_only_user_management_enforces_rbac():
    admin_role = Role.objects.create(code=Role.ADMIN, name='Admin')
    manager_role = Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')

    admin_user = User.objects.create_user(
        username='rbac_admin', email='rbac_admin@example.com', password='Password!123', role=admin_role
    )
    manager_user = User.objects.create_user(
        username='rbac_manager', email='rbac_manager@example.com', password='Password!123', role=manager_role
    )
    analyst_user = User.objects.create_user(
        username='rbac_analyst', email='rbac_analyst@example.com', password='Password!123', role=analyst_role
    )

    client = APIClient()
    url = reverse('admin-users-list')

    # Unauthenticated -> 401
    assert client.get(url).status_code == 401

    # Business Manager -> 403
    client.force_authenticate(user=manager_user)
    assert client.get(url).status_code == 403

    # Data Analyst -> 403
    client.force_authenticate(user=analyst_user)
    assert client.get(url).status_code == 403

    # Admin -> 200 and can update analyst role
    client.force_authenticate(user=admin_user)
    resp = client.get(url)
    assert resp.status_code == 200
    assert resp.data['count'] == 3

    patch_url = reverse('admin-users-detail', kwargs={'pk': analyst_user.id})
    patch_resp = client.patch(patch_url, {'role_code': Role.BUSINESS_MANAGER}, format='json')
    assert patch_resp.status_code == 200
    assert patch_resp.data['role']['code'] == Role.BUSINESS_MANAGER
