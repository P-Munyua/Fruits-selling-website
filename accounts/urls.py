from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('send-verification/', views.send_verification, name='send_verification'),
    path('verify-code/', views.verify_code, name='verify_code'),
    path('profile/', views.profile, name='profile'),
    path('address-book/', views.address_book, name='address_book'),

    # ✅ Add built-in password change view
    path(
        'password/change/',
        auth_views.PasswordChangeView.as_view(template_name='accounts/change_password.html'),
        name='change_password'
    ),
    path(
        'password/change/done/',
        auth_views.PasswordChangeDoneView.as_view(template_name='accounts/change_password_done.html'),
        name='password_change_done'
    ),
]
