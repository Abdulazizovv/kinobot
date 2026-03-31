from django.db import models


class Movie(models.Model):
    code = models.PositiveIntegerField(unique=True, db_index=True)
    title = models.CharField(max_length=255, blank=True)
    caption = models.TextField(null=True, blank=True)
    premium = models.BooleanField(default=False)
    channel_id = models.BigIntegerField()
    message_id = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.code}"
