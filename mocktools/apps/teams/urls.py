from django.urls import path
from . import views

app_name = 'teams'

urlpatterns = [
    path('',                                    views.my_teams,             name='my_teams'),
    path('<slug:slug>/',                        views.manage_team,          name='manage_team'),
    path('<slug:slug>/members/add/',            views.portal_add_member,    name='portal_add_member'),
    path('<slug:slug>/members/remove/',         views.portal_remove_member, name='portal_remove_member'),
    path('<slug:slug>/members/set-manager/',    views.portal_set_manager,   name='portal_set_manager'),
    path('<slug:slug>/members/set-roles/',      views.portal_set_member_roles, name='portal_set_member_roles'),
    path('<slug:slug>/roles/save/',             views.portal_role_save,       name='portal_role_save'),
    path('<slug:slug>/roles/<str:role_id>/delete/', views.portal_role_delete, name='portal_role_delete'),
    path('<slug:slug>/activity/',               views.activity_log,           name='activity_log'),
    path('<slug:slug>/activity/export/',        views.export_activity_log,    name='export_activity_log'),
]
