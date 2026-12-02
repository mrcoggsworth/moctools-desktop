from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/',       admin.site.urls),
    path('accounts/',    include('apps.accounts.urls')),
    path('',             include('apps.core.urls')),
    path('tools/',       include('apps.tools.urls')),
    path('admin-panel/', include('apps.admin_panel.urls')),
    path('teams/',       include('apps.teams.urls')),
]
