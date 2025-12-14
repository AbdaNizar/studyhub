from django.urls import path
from . import views

urlpatterns = [
    path("class/<int:class_id>/", views.class_chat, name="class_chat"),
    path("dm/<int:user_id>/", views.dm_chat, name="dm_chat"),
]
