import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_register_login_profile_password_and_logout_flow():
    client = APIClient()

    # 1. Register
    reg_resp = client.post(
        reverse('auth-register'),
        {
            'username': 'analyst_one',
            'email': 'analyst1@example.com',
            'password': 'StrongPassword!123',
            'password_confirm': 'StrongPassword!123',
            'role_code': 'DATA_ANALYST',
        },
        format='json',
    )
    assert reg_resp.status_code == 201
    assert 'tokens' in reg_resp.data
    assert reg_resp.data['user']['role']['code'] == 'DATA_ANALYST'

    # 2. Profile requires auth
    unauth_resp = client.get(reverse('auth-profile'))
    assert unauth_resp.status_code == 401

    # 3. Login
    login_resp = client.post(
        reverse('auth-login'),
        {'username': 'analyst_one', 'password': 'StrongPassword!123'},
        format='json',
    )
    assert login_resp.status_code == 200
    access = login_resp.data['tokens']['access']
    refresh = login_resp.data['tokens']['refresh']

    # 4. Get & Update Profile
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
    prof_resp = client.get(reverse('auth-profile'))
    assert prof_resp.status_code == 200
    assert prof_resp.data['username'] == 'analyst_one'

    patch_resp = client.patch(
        reverse('auth-profile'),
        {'department': 'Revenue Analytics'},
        format='json',
    )
    assert patch_resp.status_code == 200
    assert patch_resp.data['department'] == 'Revenue Analytics'

    # 5. Change password
    pw_resp = client.post(
        reverse('auth-change-password'),
        {
            'current_password': 'StrongPassword!123',
            'new_password': 'NewStrongPassword!456',
            'new_password_confirm': 'NewStrongPassword!456',
        },
        format='json',
    )
    assert pw_resp.status_code == 200

    # 6. Logout (blacklist refresh token)
    logout_resp = client.post(
        reverse('auth-logout'),
        {'refresh': refresh},
        format='json',
    )
    assert logout_resp.status_code == 200

    # Refreshing with blacklisted token must fail
    refresh_resp = client.post(
        reverse('auth-token-refresh'),
        {'refresh': refresh},
        format='json',
    )
    assert refresh_resp.status_code == 401
