from rest_framework import serializers
from accounts.models import User

from .models import Category, Ticket

class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = [
            'id',
            'title',
            'description',
            'category',
            'priority',
            'status',
            'assigned_to',
            'created_at',
            'updated_at',
            'resolved_at',
            'closed_at',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'resolved_at',
            'closed_at',
        ]

    def validate_assigned_to(self, user):
        if user is not None and user.role != User.Role.EXPERT:
            raise serializers.ValidationError(
                'Tickets can only be assigned to an expert.'
            )
        return user

    def validate_category(self, category):
        if not category.is_active:
            raise serializers.ValidationError(
                'Tickets must use an active category.'
            )
        return category

    def validate(self, attrs):
        request = self.context.get('request')
        if (
            self.instance is None
            and request
            and request.user.is_authenticated
            and request.user.role == User.Role.CUSTOMER
        ):
            forbidden_fields = {'status', 'assigned_to'}.intersection(self.initial_data)
            if forbidden_fields:
                raise serializers.ValidationError({
                    field: 'This field is set by the system.'
                    for field in forbidden_fields
                })
        if (
            self.instance is not None
            and request
            and request.user.is_authenticated
            and request.user.role == User.Role.EXPERT
        ):
            forbidden_fields = set(self.initial_data) - {'status'}
            if forbidden_fields:
                raise serializers.ValidationError({
                    field: 'Experts may only update ticket status.'
                    for field in forbidden_fields
                })
        return attrs


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id','name','description','is_active']
    
