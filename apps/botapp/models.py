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


class TgUser(models.Model):
    tg_id = models.BigIntegerField(unique=True, db_index=True)
    username = models.CharField(max_length=255, blank=True)
    first_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    full_name = models.CharField(max_length=511, blank=True)
    start_payload = models.CharField(max_length=255, blank=True)
    last_code = models.CharField(max_length=32, blank=True)
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_seen_at"]

    def __str__(self) -> str:
        return str(self.tg_id)


class RequiredChannel(models.Model):
    chat_id = models.BigIntegerField(unique=True, db_index=True)
    title = models.CharField(max_length=255, blank=True)
    username = models.CharField(max_length=255, blank=True)
    invite_link = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.title or str(self.chat_id)


class BotChat(models.Model):
    chat_id = models.BigIntegerField(unique=True, db_index=True)
    type = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255, blank=True)
    username = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    can_post = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return self.title or str(self.chat_id)


class UserInteraction(models.Model):
    tg_user_id = models.BigIntegerField(db_index=True)
    chat_id = models.BigIntegerField(db_index=True)
    kind = models.CharField(max_length=32, db_index=True)
    text = models.TextField(blank=True)
    payload = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.tg_user_id}:{self.kind}"
