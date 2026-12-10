from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from core.views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    ProfileView,
    RegisterView,
    RoleListView,
    health_check,
)

urlpatterns = [
    path('health/', health_check, name='health-check'),
    # Authentication & Profile
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('auth/profile/', ProfileView.as_view(), name='auth-profile'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),
    path('auth/roles/', RoleListView.as_view(), name='auth-roles'),
]
