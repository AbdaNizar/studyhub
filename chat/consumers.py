import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

from accounts.models import User
from courses.models import ClassRoom
from .models import Message

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user: User = self.scope["user"]
        if not user.is_authenticated:
            await self.close()
            return

        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        allowed = await self.is_allowed_room(user, self.room_name)
        if not allowed:
            await self.close()
            return

        self.group_name = f"room_{self.room_name}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        user: User = self.scope["user"]
        data = json.loads(text_data)
        msg = (data.get("message") or "").strip()
        if not msg:
            return

        await self.save_message(user, self.room_name, msg)

        await self.channel_layer.group_send(self.group_name, {
            "type": "chat_message",
            "username": user.username,
            "message": msg,
            "userId": user.id,
        })

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            "username": event["username"],
            "message": event["message"],
            "userId": event.get("userId", 0),
        }))

    # ---------- permissions ----------
    @database_sync_to_async
    def is_allowed_room(self, user: User, room_name: str) -> bool:
        # class room format: class-<id>
        if room_name.startswith("class-"):
            try:
                class_id = int(room_name.split("-", 1)[1])
            except:
                return False
            classroom = ClassRoom.objects.filter(id=class_id).first()
            if not classroom:
                return False
            if user.is_teacher() and classroom.teacher_id == user.id:
                return True
            if user.is_student() and user.assigned_class_id == classroom.id:
                return True
            return False

        # dm format: dm-<id1>-<id2>
        if room_name.startswith("dm-"):
            parts = room_name.split("-")
            if len(parts) != 3:
                return False
            try:
                a = int(parts[1]); b = int(parts[2])
            except:
                return False
            return user.id in (a, b)

        return False

    @database_sync_to_async
    def save_message(self, user: User, room_name: str, content: str):
        if room_name.startswith("class-"):
            class_id = int(room_name.split("-", 1)[1])
            Message.objects.create(sender=user, classroom_id=class_id, content=content)
            return

        if room_name.startswith("dm-"):
            parts = room_name.split("-")
            a = int(parts[1]); b = int(parts[2])
            other_id = b if user.id == a else a
            Message.objects.create(sender=user, recipient_id=other_id, content=content)
