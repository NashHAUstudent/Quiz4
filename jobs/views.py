from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import UpdateView, DeleteView
from django.contrib import messages
from django.views.generic.edit import CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import JobForm
from .models import Job, JobApplicant

class JobCreateView(LoginRequiredMixin, CreateView):
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_create.html'
    success_url = reverse_lazy('jobs:job_list_view')
    login_url = '/accounts/login/'  # redirect if not logged in

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


def job_list_view(request):
    jobs = Job.objects.all()
    query = request.GET.get('q')
    if query:
        jobs = jobs.filter(
            Q(job_title__icontains=query) |
            Q(job_description__icontains=query) |
            Q(location__icontains=query)
        )
    context = {'jobs': jobs}
    return render(request, 'jobs/job_list.html', context)


def job_detail_view(request, pk):
    job = get_object_or_404(Job, pk=pk)

    if not request.user.is_authenticated:
        return render(request, 'auth/401.html', status=401)

    applicants = JobApplicant.objects.filter(job=job)
    has_applied = JobApplicant.objects.filter(job=job, user=request.user).exists()

    # Handle accept/reject actions
    if request.method == 'POST' and job.user == request.user:
        applicant_id = request.POST.get('applicant_id')
        action = request.POST.get('action')
        applicant = get_object_or_404(JobApplicant, id=applicant_id, job=job)
        if action == 'accept' and applicant.status != 'offered':
            applicant.status = 'offered'
            applicant.save()
            messages.success(request, f"Accepted {applicant.user.username} for this job.")
        elif action == 'reject' and applicant.status != 'rejected':
            applicant.status = 'rejected'
            applicant.save()
            messages.success(request, f"Rejected {applicant.user.username} for this job.")
        else:
            messages.error(request, "Invalid action or applicant already processed.")
        return redirect('jobs:job_detail_view', pk=pk)

    context = {
        'job': job,
        'user': request.user,
        'applicants': applicants,
        'has_applied': has_applied,
    }
    return render(request, 'jobs/job_detail.html', context)


class JobUpdateView(LoginRequiredMixin, UpdateView):
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_update.html'

    def get_object(self, queryset=None):
        job = super().get_object(queryset)
        if job.user != self.request.user:
            raise PermissionError("You do not have permission to edit this job.")
        return job

    def get_success_url(self):
        return reverse_lazy('jobs:job_detail_view', kwargs={'pk': self.object.pk})


class JobDeleteView(LoginRequiredMixin, DeleteView):
    model = Job
    template_name = 'jobs/job_delete.html'
    success_url = reverse_lazy('jobs:job_list_view')

    def get_object(self, queryset=None):
        job = super().get_object(queryset)
        if job.user != self.request.user:
            raise PermissionError("You do not have permission to delete this job.")
        return job


def job_apply(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return render(request, 'auth/401.html', status=401)

        resume = request.FILES.get('resume')
        if not resume:
            messages.error(request, 'Please upload your resume.')
            return render(request, 'jobs/job_apply.html', {'job': job})

        if JobApplicant.objects.filter(job=job, user=request.user).exists():
            messages.error(request, 'You have already applied for this job.')
            return redirect('jobs:job_detail_view', pk=job.pk)


        JobApplicant.objects.create(
            job=job,
            user=request.user,
            resume=resume
        )
        messages.success(request, 'Application submitted successfully!')
        return redirect('jobs:job_detail_view', pk=job.pk)

    return render(request, 'jobs/job_apply.html', {'job': job})


def update_application_status(request, applicant_id):
    applicant = get_object_or_404(JobApplicant, id=applicant_id)

    # Only the job poster (owner) can change status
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