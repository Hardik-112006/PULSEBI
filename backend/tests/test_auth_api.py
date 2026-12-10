import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from core.models import Role, User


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


@pytest.mark.django_db
@pytest.mark.parametrize('role_code,role_name', [
    (Role.ADMIN, 'Admin'),
    (Role.BUSINESS_MANAGER, 'Business Manager'),
    (Role.DATA_ANALYST, 'Data Analyst'),
])
def test_change_password_independently_for_all_roles(role_code, role_name):
    role = Role.objects.create(code=role_code, name=role_name)
    initial_pw = 'InitialPass!123'
    new_pw = f'{role_code.split("_")[0].title()}Secure!2026'

    user = User.objects.create_user(
        username=f'user_{role_code.lower()}',
        email=f'{role_code.lower()}@company.local',
        password=initial_pw,
        role=role,
    )
    other_user = User.objects.create_user(
        username=f'other_{role_code.lower()}',
        email=f'other_{role_code.lower()}@example.com',
        password=initial_pw,
        role=role,
    )

    client = APIClient()
    login_resp = client.post(
        reverse('auth-login'),
        {'username': user.username, 'password': initial_pw},
        format='json',
    )
    assert login_resp.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_resp.data['tokens']['access']}")

    # 1. Incorrect current password rejected
    bad_curr = client.post(
        reverse('auth-change-password'),
        {
            'current_password': 'WrongPassword!1',
            'new_password': new_pw,
            'new_password_confirm': new_pw,
        },
        format='json',
    )
    assert bad_curr.status_code == 400

    # 2. Same as current password rejected
    same_pw = client.post(
        reverse('auth-change-password'),
        {
            'current_password': initial_pw,
            'new_password': initial_pw,
            'new_password_confirm': initial_pw,
        },
        format='json',
    )
    assert same_pw.status_code == 400

    # 3. Mismatched confirmation rejected
    mismatch = client.post(
        reverse('auth-change-password'),
        {
            'current_password': initial_pw,
            'new_password': new_pw,
            'new_password_confirm': 'DifferentPass!789',
        },
        format='json',
    )
    assert mismatch.status_code == 400

    # 4. Valid password update succeeds and hashes password
    ok_resp = client.post(
        reverse('auth-change-password'),
        {
            'current_password': initial_pw,
            'new_password': new_pw,
            'new_password_confirm': new_pw,
        },
        format='json',
    )
    assert ok_resp.status_code == 200
    user.refresh_from_db()
    assert user.password != new_pw
    assert user.check_password(new_pw)

    # 5. Old password no longer works, new password works
    client.credentials()
    assert client.post(
        reverse('auth-login'), {'username': user.username, 'password': initial_pw}, format='json'
    ).status_code == 400
    assert client.post(
        reverse('auth-login'), {'username': user.username, 'password': new_pw}, format='json'
    ).status_code == 200

    # 6. Other user's password was not modified
    assert client.post(
        reverse('auth-login'), {'username': other_user.username, 'password': initial_pw}, format='json'
    ).status_code == 200
