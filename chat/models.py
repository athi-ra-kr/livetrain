from django.conf import settings
from django.db import models


class ChatMessage(models.Model):
    session = models.ForeignKey(
        'training.LiveSession', on_delete=models.CASCADE, related_name='chat_messages'
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_messages')
    text = models.CharField(max_length=1000)

    is_deleted = models.BooleanField(default=False)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='deleted_chat_messages',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user}: {self.text[:40]}"

    def soft_delete(self, by_user):
        self.is_deleted = True
        self.deleted_by = by_user
        self.save(update_fields=['is_deleted', 'deleted_by'])
