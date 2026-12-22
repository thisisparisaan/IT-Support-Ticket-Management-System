from django.contrib import admin
from accounts.models import User
from .models import Ticket, Category


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'assigned_to':
            kwargs['queryset'] = User.objects.filter(role=User.Role.EXPERT)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


admin.site.register(Category)