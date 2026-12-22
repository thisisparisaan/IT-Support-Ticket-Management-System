import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone

class Ticket(models.Model):

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        PENDING = 'PENDING', 'Pending'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    # class Category(models.TextChoices):
    #     HARDWARE = 'HARDWARE', 'Hardware'
    #     SOFTWARE = 'SOFTWARE', 'Software'
    #     NETWORK = 'NETWORK', 'Network'
    #     ACCOUNTS = 'ACCOUNTS', 'Accounts'
    #     EMAIL = 'EMAIL', 'Email'
    #     SECURITY = 'SECURITY', 'Security'
    #     PRINTER = 'PRINTER', 'Printer'
    #     OTHER = 'OTHER', 'Other'
    
  
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete = models.PROTECT,
        related_name='created_tickets'
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete= models.SET_NULL,
        related_name= 'assigned_tickets'
    )
    category = models.ForeignKey(
        'Category',
        on_delete= models.PROTECT,
        related_name='tickets'
    
        )

    priority = models.CharField(max_length=10, choices=Priority.choices,default=Priority.MEDIUM)
    status = models.CharField(max_length=20,choices=Status.choices,default=Status.OPEN)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    resolved_at=models.DateTimeField(null=True,blank=True)
    closed_at=models.DateTimeField(null=True,blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['created_at'])

        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        should_check_status = update_fields is None or 'status' in update_fields
        previous_status = None
        if not self._state.adding and should_check_status:
            previous_status = (
                type(self).objects.filter(pk=self.pk)
                .values_list('status', flat=True)
                .first()
            )

        if should_check_status and (
            self._state.adding or previous_status != self.status
        ):
            if self.status == self.Status.RESOLVED:
                self.resolved_at = timezone.now()
                self.closed_at = None
            elif self.status == self.Status.CLOSED:
                self.closed_at = timezone.now()
            else:
                self.resolved_at = None
                self.closed_at = None

            if update_fields is not None:
                kwargs['update_fields'] = set(update_fields) | {
                    'resolved_at',
                    'closed_at',
                }

        super().save(*args, **kwargs)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
        
    def __str__(self):
        return self.name



    

