from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from apps.messages_scraper.views_web import dashboard, messages_list, providers_list

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='dashboard'),
    path('dashboard/', dashboard, name='dashboard-named'),
    path('mensagens/', messages_list, name='messages-list'),
    path('providers/', providers_list, name='providers-list'),
    path('api/', include('apps.messages_scraper.urls')),

    # Swagger UI:
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

