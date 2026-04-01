from django.contrib import admin
from apps.botapp.models import Movie, TgUser, RequiredChannel, BotChat, UserInteraction


admin.site.register(Movie)
admin.site.register(TgUser)
admin.site.register(RequiredChannel)
admin.site.register(BotChat)
admin.site.register(UserInteraction)
