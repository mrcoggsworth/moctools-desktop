from django.urls import path
from . import views

app_name = 'tools'

urlpatterns = [
    path('regex-tester/',       views.regex_tester,       name='regex_tester'),
    path('password-generator/', views.password_generator, name='password_generator'),
    path('favorite/',           views.toggle_favorite,    name='toggle_favorite'),
    path('hash-generator/',     views.hash_generator,     name='hash_generator'),
    path('base64/',             views.base64_tool,        name='base64'),
    path('jwt-decoder/',        views.jwt_decoder,        name='jwt_decoder'),
    path('cyberchef/',          views.cyberchef,          name='cyberchef'),
    # Generic spec-based tool endpoint — handles any SPEC_REGISTRY slug
    path('run/<str:slug>/',     views.run_spec_tool,      name='run_spec_tool'),
]
