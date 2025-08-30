from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from .models import Profile, CustomUser
from jobs.models import Job, JobApplicant
from django.contrib.auth.decorators import login_required
from .forms import ProfileForm

# Create your views here.

def signup_view(request):
    if request.user.is_authenticated:
        messages.info(request, 'You are already signed in.')
        return redirect('home')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        # Validate required fields
        if not all([email, username, password, confirm_password]):
            messages.error(request, 'All fields are required.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        # Validate email format
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        # Username validation
        if len(username) < 3:
            messages.error(request, 'Username must be at least 3 characters long.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        if not username.isalnum():
            messages.error(request, 'Username can only contain letters and numbers.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        # Password validation
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})

        # Check existing users
        try:
            if CustomUser.objects.filter(email__iexact=email).exists():
                messages.error(request, 'This email is already registered.')
                return render(request, 'auth/signup.html', {'username': username})

            if CustomUser.objects.filter(username__iexact=username).exists():
                messages.error(request, 'This username is already taken.')
                return render(request, 'auth/signup.html', {'email': email})

            # Create user
            user = CustomUser.objects.create_user(
                email=email.lower(),
                username=username,
                password=password
            )

            messages.success(request, 'Account created successfully! Please sign in.')
            return redirect('auth:signin')

        except IntegrityError:
            messages.error(request, 'An error occurred while creating your account. Please try again.')
            return render(request, 'auth/signup.html', {'email': email, 'username': username})
    return render(request, 'auth/signup.html')


def signin_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        # If email or password is empty
        if not email or not password:
            messages.error(request, 'Please enter both email and password.')
            return redirect('auth:signin')

        user = authenticate(request, email=email, password=password)
        if user is not None:
            login(request, user)
            return redirect('auth:profile_view')  # Or wherever you want logged-in users to go
        else:
            messages.error(request, 'Invalid email or password')
            return redirect('auth:signin')  # Redirect clears duplicate POST messages

    return render(request, 'auth/signin.html')

def profile_view(request):
    if not request.user.is_authenticated:
        messages.error(request, 'Please sign in first.')
        return redirect('auth:signin')

    profile = Profile.objects.filter(user=request.user).first()
    if not profile:
        messages.info(request, 'Profile does not exist.')
        return redirect('auth:profile_create')

    user = request.user

    if user.is_staff and user.is_active:
        # Staff can see jobs they posted and applicants
        job_posted = Job.objects.filter(user=user)
        job_info = []
        for job in job_posted:
            applicants = JobApplicant.objects.filter(job=job)
            job_info.append({
                'job': job,
                'applicants': applicants,
            })
        context = {
            'profile': profile,
            'job_info': job_info,
            'user': user,
        }
    else:
        # Regular user sees jobs they applied to and their status
        applied_jobs = JobApplicant.objects.filter(user=user).select_related('job')
        context = {
            'profile': profile,
            'applied_jobs': applied_jobs,
            'user': user,
        }

    return render(request, 'auth/profile_view.html', context)

def logout_view(request):
    logout(request)
    return redirect('auth:signin')


def update_application_status(request, applicant_id):
    applicant = get_object_or_404(JobApplicant, id=applicant_id)


    if applicant.job.user != request.user:
        messages.error(request, "You do not have permission to update this application.")
        return redirect('jobs:job_detail_view', pk=applicant.job.pk)

    if request.method == "POST":
        new_status = request.POST.get('status')
        if new_status in ['applied', 'interviewing', 'offered', 'rejected']:
            applicant.status = new_status
            applicant.save()
            messages.success(request, f"{applicant.user.username}'s application status updated to {new_status}.")
        else:
            messages.error(request, "Invalid status selected.")

    return redirect('jobs:job_detail_view', pk=applicant.job.pk)

@login_required
def edit_profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('auth:edit_profile')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'auth/profile_edit.html', {'form': form, 'profile': profile})
