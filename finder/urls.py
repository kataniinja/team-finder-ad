from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, re_path
from django.views.generic import RedirectView

from community import views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='projects')),
    path('admin/', admin.site.urls),
    path('project/list/', views.projects, name='projects'),
    path('projects/list/', views.projects),
    path('projects/create-project/', views.project_form, name='create'),
    path('projects/<int:pk>/', views.project, name='project'),
    path('projects/<int:pk>/edit/', views.project_form, name='edit'),
    path('projects/<int:pk>/complete/', views.complete, name='complete'),
    re_path(r'^projects/(?P<pk>[0-9]+)/toggle-participate/?$', views.participate, name='join'),
    path('users/list/', views.participants, name='people'),
    path('users/register/', views.register, name='register'),
    path('users/login/', views.sign_in, name='login'),
    path('users/logout/', views.sign_out, name='logout'),
    path('users/edit-profile/', views.edit_profile, name='profile_edit'),
    path('users/change-password/', views.password, name='password'),
    path('users/<int:pk>/', views.profile, name='profile'),
    path('users/skills/', views.suggestions, name='suggest'),
    path('users/<int:pk>/skills/add/', views.change_skill, name='add_skill'),
    path('users/<int:pk>/skills/add', views.change_skill),
    path('users/<int:pk>/skills/<int:skill_id>/remove/', views.change_skill, name='remove'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
