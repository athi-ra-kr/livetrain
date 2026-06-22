from django.urls import path

from . import views

app_name = 'training'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('live-now/', views.live_now_view, name='live_now'),
    path('profile/', views.profile_view, name='profile'),
    path('session/<int:pk>/', views.session_room_view, name='session_room'),
    path('session/<int:pk>/leave/', views.session_leave_view, name='session_leave'),

    path('admin-panel/sessions/', views.admin_session_list_view, name='admin_session_list'),
    path('admin-panel/sessions/new/', views.admin_session_create_view, name='admin_session_create'),
    path('admin-panel/sessions/<int:pk>/edit/', views.admin_session_edit_view, name='admin_session_edit'),
    path('admin-panel/sessions/<int:pk>/go-live/', views.admin_session_go_live_view, name='admin_session_go_live'),
    path('admin-panel/sessions/<int:pk>/broadcast/', views.admin_broadcast_view, name='admin_broadcast'),
    path('admin-panel/sessions/<int:pk>/end/', views.admin_session_end_view, name='admin_session_end'),
    path('admin-panel/sessions/<int:pk>/attendance/', views.admin_session_attendance_view, name='admin_session_attendance'),
    path('admin-panel/sessions/<int:pk>/attendance/export/', views.admin_session_attendance_export_view, name='admin_session_attendance_export'),
]
