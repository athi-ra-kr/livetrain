from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('admin-panel/groups/', views.group_list_view, name='group_list'),
    path('admin-panel/groups/new/', views.group_create_view, name='group_create'),
    path('admin-panel/groups/<int:pk>/edit/', views.group_edit_view, name='group_edit'),
    path('admin-panel/groups/<int:pk>/delete/', views.group_delete_view, name='group_delete'),

    path('admin-panel/users/', views.user_list_view, name='user_list'),
    path('admin-panel/users/new/', views.user_create_view, name='user_create'),
    path('admin-panel/users/<int:pk>/edit/', views.user_edit_view, name='user_edit'),
    path('admin-panel/users/<int:pk>/toggle-active/', views.user_toggle_active_view, name='user_toggle_active'),
    path('admin-panel/users/<int:pk>/reset-password/', views.user_reset_password_view, name='user_reset_password'),
    path('admin-panel/users/bulk-import/', views.user_bulk_import_view, name='user_bulk_import'),
]
