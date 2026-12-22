from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet
from accounts.models import User

from .models import Category, Ticket
from .permissions import IsAdminRole, TicketPermission
from .serializers import CategorySerializer, TicketSerializer

class TicketViewSet(ModelViewSet):
    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.ADMIN:
            return Ticket.objects.all()
        if user.role == User.Role.EXPERT:
            return Ticket.objects.filter(assigned_to=user)
        return Ticket.objects.filter(customer=user)

    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, TicketPermission]

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        if self.request.user.role == User.Role.ADMIN:
            return Category.objects.all()
        return Category.objects.filter(is_active=True)

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsAdminRole()]


