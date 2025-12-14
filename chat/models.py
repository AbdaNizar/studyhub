from django.db import models
from django.conf import settings

class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="received_messages")
    classroom_id = models.IntegerField(null=True, blank=True)  # class chat
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.recipient_id:
            return f"DM {self.sender_id}->{self.recipient_id}"
        return f"Class({self.classroom_id}) {self.sender_id}"
