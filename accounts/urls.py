from django.urls import path
from .views import CustomerLoginView, forgot_password, register, reset_password, verify_otp,logout_page, profile

from django.contrib.auth import views as auth_views

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', CustomerLoginView.as_view(), name='login'),
    path('logout/', logout_page, name='logout'),
    path('forgot-password/', forgot_password, name='forgot-password'),
    path('verify-otp/', verify_otp, name='verify-otp'),
    path('reset-password/', reset_password, name='reset-password'),

    path('profile/',profile, name = 'profile')
]
