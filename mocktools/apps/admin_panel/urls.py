from django.urls import path
from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('',                                        views.dashboard,      name='dashboard'),
    path('users/',                                  views.user_list,      name='user_list'),
    path('users/<str:username>/',                   views.user_detail,    name='user_detail'),
    path('users/<str:username>/set-roles/',         views.set_roles,      name='set_roles'),
    path('users/<str:username>/set-role/',          views.set_role,       name='set_role'),
    path('users/<str:username>/toggle-active/',     views.toggle_active,  name='toggle_active'),
    path('users/<str:username>/toggle-verified/',   views.toggle_verified, name='toggle_verified'),
    path('audit/',                                  views.audit_log,      name='audit_log'),
    path('tools/',                                  views.tool_access,    name='tool_access'),
    path('tools/<str:slug>/set-roles/',             views.set_tool_roles, name='set_tool_roles'),
    path('roles/',                                  views.role_list,      name='role_list'),
    path('roles/save/',                             views.role_save,      name='role_save'),
    path('roles/<str:slug>/delete/',               views.role_delete,    name='role_delete'),
    path('teams/',                              views.team_list,             name='team_list'),
    path('teams/<slug:slug>/',                  views.team_detail,           name='team_detail'),
    path('teams/<slug:slug>/members/add/',      views.team_member_add,       name='team_member_add'),
    path('teams/<slug:slug>/members/remove/',   views.team_member_remove,    name='team_member_remove'),
    path('teams/<slug:slug>/members/set-manager/', views.team_member_set_manager, name='team_member_set_manager'),
    path('teams/<slug:slug>/tools/',            views.team_grant_tools,      name='team_grant_tools'),
    path('teams/<slug:slug>/delete/',           views.team_delete,           name='team_delete'),
]
