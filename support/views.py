from django.shortcuts import get_object_or_404
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated

from accounts.models import User
from tickets.models import Ticket
from .models import TicketComment
from .serializers import TicketCommentSerializer


class TicketCommentListCreateView(ListCreateAPIView):
    serializer_class = TicketCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_accessible_tickets(self):
        user = self.request.user
        if user.role == User.Role.ADMIN:
            return Ticket.objects.all()
        if user.role == User.Role.EXPERT:
            return Ticket.objects.filter(assigned_to=user)
        if user.role == User.Role.CUSTOMER:
            return Ticket.objects.filter(customer=user)
        return Ticket.objects.none()

    def get_ticket(self):
        return get_object_or_404(
            self.get_accessible_tickets(),
            pk=self.kwargs['ticket_id'],
        )

    def get_queryset(self):
        return TicketComment.objects.filter(
            ticket=self.get_ticket(),
        ).select_related('author')

    def perform_create(self, serializer):
        serializer.save(
            ticket=self.get_ticket(),
            author=self.request.user,
        )
