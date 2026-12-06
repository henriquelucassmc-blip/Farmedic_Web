from django.contrib import admin
from django.contrib.auth.views import LoginView
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from estoque.forms import LoginFarmedicForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('django.contrib.auth.urls')),
    path(
        '',
        LoginView.as_view(
            template_name='registration/login.html',
            authentication_form=LoginFarmedicForm,
        ),
        name='login',
    ),
    path('', include('estoque.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )