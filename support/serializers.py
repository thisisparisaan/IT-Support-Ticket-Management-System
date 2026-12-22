from rest_framework import serializers

from .models import TicketComment


class TicketCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketComment
        fields = ['id', 'body', 'author', 'created_at']
        read_only_fields = ['id', 'author', 'created_at']
