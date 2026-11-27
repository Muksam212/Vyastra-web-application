import random
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.utils import timezone
from django.contrib.auth import logout

from twilio.rest import Client

from .forms import RegisterForm



class CustomerLoginView(LoginView):
    template_name = 'accounts/login.html'

    def form_valid(self, form):
        user = self.request.user
        super().form_valid(form)
        messages.success(self.request, f'Login successful. Welcome back! {user.username}')
        return redirect("/") 

    def form_invalid(self, form):
        messages.error(self.request, 'Invalid username or password.')
        return super().form_invalid(form)


def register(request):
    form = RegisterForm()
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Registration successful. You can now log in.')
            return redirect('login')
        messages.error(request, 'Please correct the errors and try again.')
    return render(request, 'accounts/register.html', {'form': form})


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            messages.error(request, 'No account was found with that email address.')
            return render(request, 'accounts/forgot_password.html')
        otp = f'{random.randint(0, 999999):06d}'
        request.session['password_reset_otp'] = otp
        request.session['password_reset_user_id'] = user.id
        request.session['password_reset_expires'] = (timezone.now() + timedelta(minutes=10)).timestamp()
        request.session['password_reset_verified'] = False
        request.session.modified = True
        try:
            send_mail(
                'Vystra Password Reset OTP',
                f'Your Vystra password reset OTP is {otp}. It expires in 10 minutes.',
                getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@vystra.local'),
                [user.email],
                fail_silently=False,
            )
        except Exception:
            # In local development the console backend can be used, while configured SMTP
            # will deliver the same OTP to the customer's email in production.
            messages.error(request, 'We could not send the OTP email. Please try again.')
            return render(request, 'accounts/forgot_password.html')
        messages.success(request, 'OTP sent to your email address.')
        return redirect('verify-otp')
    return render(request, 'accounts/forgot_password.html')


def verify_otp(request):
    if not request.session.get('password_reset_user_id'):
        messages.error(request, 'Please request a new OTP first.')
        return redirect('forgot-password')
    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()
        expected = request.session.get('password_reset_otp')
        expires = request.session.get('password_reset_expires', 0)
        if not expected or timezone.now().timestamp() > float(expires):
            messages.error(request, 'This OTP has expired. Please request a new one.')
            return redirect('forgot-password')
        if otp != expected:
            messages.error(request, 'Invalid OTP. Please try again.')
            return render(request, 'accounts/verify_otp.html')
        request.session['password_reset_verified'] = True
        request.session.pop('password_reset_otp', None)
        request.session.pop('password_reset_expires', None)
        request.session.modified = True
        messages.success(request, 'OTP verified successfully. Enter your new password.')
        return redirect('reset-password')
    return render(request, 'accounts/verify_otp.html')


def reset_password(request):
    user_id = request.session.get('password_reset_user_id')
    if not user_id or not request.session.get('password_reset_verified'):
        messages.error(request, 'Please verify the OTP before changing your password.')
        return redirect('forgot-password')
    user = User.objects.filter(id=user_id).first()
    if not user:
        messages.error(request, 'Account not found. Please start again.')
        return redirect('forgot-password')
    form = SetPasswordForm(user=user)
    if request.method == 'POST':
        form = SetPasswordForm(user=user, data=request.POST)
        if form.is_valid():
            form.save()
            request.session.pop('password_reset_user_id', None)
            request.session.pop('password_reset_verified', None)
            request.session.modified = True
            messages.success(request, 'Password changed successfully. You can now log in.')
            return redirect('login')
        messages.error(request, 'Please enter matching valid passwords.')
    return render(request, 'accounts/reset_password.html', {'form': form})



def logout_page(request):
    logout(request)
    messages.success(request, "Logout Successful")
    return redirect('/')



def profile(request):
    return render(request, "accounts/my_profile.html")