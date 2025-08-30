from .models import JobApplicant

def latest_job_status(request):
    if request.user.is_authenticated:
        latest_application = JobApplicant.objects.filter(user=request.user).order_by('-applied_date').first()
        if latest_application:
            return {'latest_job_status': latest_application.status}
    return {'latest_job_status': None}
