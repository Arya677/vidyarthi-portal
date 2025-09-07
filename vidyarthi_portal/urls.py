from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('student/', include('students.urls')),
    path('faculty/', include('faculty.urls')),
    path('chat/', include('chat.urls', namespace='chat')),
    path("academics/", include(("academics.urls", "academics"), namespace="academics")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
