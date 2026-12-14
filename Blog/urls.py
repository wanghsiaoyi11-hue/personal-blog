from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from blogs import views as blog_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/register/', blog_views.RegisterView.as_view(), name='register'),
    path('accounts/settings/', blog_views.SettingsView.as_view(), name='settings'),
    path('', include('blogs.urls')),
]
