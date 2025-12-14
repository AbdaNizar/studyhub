from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.db import models

from accounts.models import User
from courses.models import ClassRoom
from .models import Message


@login_required
def class_chat(request, class_id: int):
    user: User = request.user

    classroom = ClassRoom.objects.filter(id=class_id).first()
    if not classroom:
        raise Http404()

    # Permissions
    if user.is_teacher() and classroom.teacher_id != user.id:
        raise Http404()
    if user.is_student() and user.assigned_class_id != classroom.id:
        raise Http404()

    room_name = f"class-{class_id}"

    # Historique (50 derniers messages)
    history = Message.objects.filter(classroom_id=class_id).select_related("sender").order_by("-created_at")[:50]
    history = list(reversed(history))

    return render(request, "chat/room.html", {
        "title": f"Chat - {classroom.name}",
        "room_name": room_name,
        "messages_history": history,
    })


@login_required
def dm_chat(request, user_id: int):
    me: User = request.user
    if user_id == me.id:
        raise Http404()

    other = User.objects.filter(id=user_id, is_active=True).first()
    if not other:
        raise Http404()

    # Autoriser DM :
    # teacher <-> student de sa classe, ou student <-> teacher de sa classe
    allowed = False
    if me.is_teacher() and other.is_student():
        allowed = (
            other.assigned_class_id is not None and
            ClassRoom.objects.filter(teacher=me, id=other.assigned_class_id).exists()
        )
    elif me.is_student() and other.is_teacher():
        allowed = (
            me.assigned_class_id is not None and
            me.assigned_class.teacher_id == other.id
        )

    if not allowed:
        raise Http404()

    # Room name stable
    a, b = sorted([me.id, other.id])
    room_name = f"dm-{a}-{b}"

    # Historique DM (50 derniers)
    history = Message.objects.filter(
        models.Q(sender_id=a, recipient_id=b) | models.Q(sender_id=b, recipient_id=a)
    ).select_related("sender").order_by("-created_at")[:50]
    history = list(reversed(history))

    return render(request, "chat/room.html", {
        "title": f"DM avec {other.username}",
        "room_name": room_name,
        "messages_history": history,
    })
