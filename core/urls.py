from django.urls import path, reverse_lazy
from . import views 
from .views import activate_view
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home_redirect, name='home'),
    
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    
    path('dashboard/', views.dashboard_view, name='dashboard'),    
    path('activate/<uid>/<token>/', activate_view, name='activate'),
    
    path(
        'password_reset/',
        auth_views.PasswordResetView.as_view(
            template_name="core/password_reset.html",
            email_template_name="core/password_reset_email.html",
            subject_template_name="core/password_reset_subject.txt",
            success_url=reverse_lazy('login')   # after sending email -> redirect to login
        ),
        name='password_reset'
    ),

    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name="core/password_reset_confirm.html",
            success_url=reverse_lazy('login')   # after setting password -> login
        ),
        name='password_reset_confirm'
    ),   
]