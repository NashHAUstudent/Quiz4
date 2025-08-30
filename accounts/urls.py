from django.urls import path
from .views import signin_view, profile_view, logout_view, signup_view, edit_profile

app_name = 'auth'

urlpatterns = [
    path('signup/', signup_view, name='signup'),
    path('signin/', signin_view, name='signin'),
    path('signout/', logout_view, name='signout'),
    path('profile/', profile_view, name='profile_view'),
    path('profile/edit/', edit_profile, name='edit_profile'),
]