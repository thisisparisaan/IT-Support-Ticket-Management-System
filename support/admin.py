from django.contrib import admin
from .models import TicketComment


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'author', 'created_at']
    list_filter = ['created_at']
    search_fields = ['body', 'author__username', 'ticket__title']
    readonly_fields = ['created_at']
