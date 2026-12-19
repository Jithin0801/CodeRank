"""CodeRank URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.urls.conf import include
from django.views.generic.base import TemplateView
from django.conf import settings
from django.conf.urls.static import static

from CodeRank import health

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/live', health.live),
    path('health/ready', health.ready),
    path('',  TemplateView.as_view(
        template_name='login_module/home.html'), name='Home'),
    path('', include("login_module.urls")),
    path('', include("home_module.urls")),
    path('', include("practice_module.urls")),
    path('', include("compiler_module.urls")),
    path('', include("compete_module.urls")),
    path('', include("tutorial_module.urls")),
    path('', include("leaderboard_module.urls")),
    path('', include("blog_module.urls")),
    path('', include("admin_module.urls"))


]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
