from django.urls import path
from . import views

app_name = "chat"

urlpatterns = [
    path('', views.chat_home, name='home'),
    path("inbox/", views.inbox, name="messages_inbox"),
    path('room/', views.chat_room, name='room'),          
    path('api/messages/', views.api_messages, name='api_messages'),
    path('api/send/', views.api_send, name='api_send'),
    path("room/<int:course_id>/<int:semester>/", views.chat_room, name="chat_room"),
    path("api/clear/<int:room_id>/", views.clear_chat, name="clear_chat"),

]
