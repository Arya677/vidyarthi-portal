from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_str, force_bytes
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.auth.tokens import default_token_generator

from core.models import UserProfile
from students.models import Student
from faculty.models import Faculty

def home_redirect(request):
    return redirect('login')

def register_view(request):
    if request.method == 'POST':
        full_name = request.POST['full_name']
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password1']
        confirm_password = request.POST['password2']
        role = request.POST['role']

        if password != confirm_password:
            return render(request, 'core/register.html', {'error': 'Passwords do not match'})

        if User.objects.filter(username=username).exists():
            return render(request, 'core/register.html', {'error': 'Username already exists'})

        if User.objects.filter(email=email).exists():
            return render(request, 'core/register.html', {'error': 'Email already registered'})

        user = User.objects.create_user(username=username, password=password)
        user.email = email
        user.first_name = full_name
        user.is_active = False
        user.save()

        UserProfile.objects.create(user=user, role=role)

        if role == 'student':
            Student.objects.create(
                user=user,
                full_name=full_name,
                email=email
            )
        elif role == 'faculty':
            messages.success(request, "Faculty registration submitted. Please wait for email verification & admin approval.")
        elif role == 'department_admin':
            messages.success(request, "Department admin registration submitted. Please wait for email verification & approval.")

        current_site = get_current_site(request)
        subject = 'Activate your Vidyarthi Portal Account'
        message = render_to_string('core/activation_email.html', {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': default_token_generator.make_token(user),
        })
        send_mail(
            subject,
            message,
            'no-reply@vidyarthiportal.com',
            [email],
            fail_silently=False
        )

        messages.success(request, 'Account created! Please check your email to activate your account.')
        return redirect('login')

    return render(request, 'core/register.html')


def activate_view(request, uid, token):
    try:
        uid = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        profile = get_object_or_404(UserProfile, user=user)

        user.is_active = True
        user.save()

        if profile.role == 'student':
            profile.is_verified = True 
            profile.save()

        elif profile.role == 'faculty':
            profile.is_verified = False
            profile.save()
            Faculty.objects.get_or_create(
                user=user,
                defaults={'name': user.first_name, 'email': user.email}
            )

        messages.success(request, 'Your account has been activated. You can now login.')
        return redirect('login')
    else:
        return render(request, 'core/activation_invalid.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, 'Account not activated. Please check your email.')
                return redirect('login')

            try:
                profile = UserProfile.objects.get(user=user)

                if profile.role == 'faculty' and not profile.is_verified:
                    messages.error(request, 'Your account is pending admin approval.')
                    logout(request)
                    return redirect('login')

                login(request, user)

                if profile.role == 'student':
                    return redirect('students:student_dashboard')
                elif profile.role == 'faculty':
                    return redirect('faculty:faculty_dashboard')
                else:
                    messages.error(request, 'Invalid role assigned. Contact admin.')
                    return redirect('login')

            except UserProfile.DoesNotExist:
                logout(request)
                messages.error(request, 'User role not found.')
                return redirect('login')

        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'core/login.html')



def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard_view(request):
    user = request.user
    try:
        profile = UserProfile.objects.get(user=user)
        if profile.role == 'student':
            return redirect('student_dashboard')
        elif profile.role == 'faculty':
            return redirect('faculty_dashboard')
    except UserProfile.DoesNotExist:
        logout(request)
        return redirect('login')
