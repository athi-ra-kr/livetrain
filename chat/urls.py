from django.urls import path

from . import views

app_name = 'chat'

urlpatterns = [
    path('session/<int:pk>/poll/', views.poll_messages_view, name='poll'),
    path('session/<int:pk>/send/', views.send_message_view, name='send'),
    path('session/<int:pk>/message/<int:message_id>/delete/', views.delete_message_view, name='delete'),
    path('session/<int:pk>/toggle/', views.toggle_chat_view, name='toggle'),
]
