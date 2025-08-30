from django.urls import path

from .views import job_list_view, job_detail_view, JobUpdateView, JobDeleteView, job_apply, JobCreateView, update_application_status

app_name = 'jobs'

urlpatterns = [
    path('', job_list_view, name='job_list_view'),
    path('create/', JobCreateView.as_view(), name='job_create_view'),
    path('<int:pk>/', job_detail_view, name='job_detail_view'),
    path('<int:pk>/update/', JobUpdateView.as_view(), name='job_update_view'),
    path('<int:pk>/delete/', JobDeleteView.as_view(), name='job_delete_view'),
    path('<int:pk>/apply/', job_apply, name='job_apply'),

path('applicant/<int:applicant_id>/update-status/', update_application_status, name='update_application_status'),



]