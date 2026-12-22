from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .admin import TicketAdmin
from .models import Category, Ticket


User = get_user_model()


class TicketAccessTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='customer',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        self.other_customer = User.objects.create_user(
            username='other-customer',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        self.expert = User.objects.create_user(
            username='expert',
            password='ExpertPass9!',
            role=User.Role.EXPERT,
        )
        self.other_expert = User.objects.create_user(
            username='other-expert',
            password='ExpertPass9!',
            role=User.Role.EXPERT,
        )
        self.admin = User.objects.create_user(
            username='admin',
            password='AdminPass9!',
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name='General')

    def create_ticket(self, customer=None, assigned_to=None, title='Test ticket'):
        return Ticket.objects.create(
            customer=customer or self.customer,
            title=title,
            description='Ticket used for access-control tests.',
            category=self.category,
            assigned_to=assigned_to,
        )

    def ticket_detail_url(self, ticket):
        return reverse('ticket-detail', args=[ticket.id])

    def test_customer_can_only_view_their_own_tickets(self):
        own_ticket = self.create_ticket()
        other_ticket = self.create_ticket(
            customer=self.other_customer,
            title='Other customer ticket',
        )
        self.client.force_authenticate(user=self.customer)

        response = self.client.get(reverse('ticket-list'))
        other_response = self.client.get(self.ticket_detail_url(other_ticket))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item['id'] for item in response.data},
            {str(own_ticket.id)},
        )
        self.assertEqual(other_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_customer_cannot_update_their_ticket(self):
        ticket = self.create_ticket()
        self.client.force_authenticate(user=self.customer)

        response = self.client.patch(
            self.ticket_detail_url(ticket),
            {'status': Ticket.Status.CLOSED},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_customer_ticket_creation_defaults_to_open_and_unassigned(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            reverse('ticket-list'),
            {
                'title': 'New customer ticket',
                'description': 'A new issue.',
                'category': self.category.id,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        ticket = Ticket.objects.get(pk=response.data['id'])
        self.assertEqual(ticket.status, Ticket.Status.OPEN)
        self.assertIsNone(ticket.assigned_to)

    def test_customer_cannot_set_status_or_assignee_on_creation(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            reverse('ticket-list'),
            {
                'title': 'Attempted override',
                'description': 'The API should reject these fields.',
                'category': self.category.id,
                'status': Ticket.Status.CLOSED,
                'assigned_to': self.expert.id,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Ticket.objects.exists())

    def test_customer_cannot_create_ticket_with_inactive_category(self):
        inactive_category = Category.objects.create(
            name='Inactive',
            is_active=False,
        )
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            reverse('ticket-list'),
            {
                'title': 'Inactive category ticket',
                'description': 'This category should not be selectable.',
                'category': inactive_category.id,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Ticket.objects.exists())

    def test_expert_can_view_and_update_only_assigned_tickets(self):
        assigned_ticket = self.create_ticket(assigned_to=self.expert)
        unassigned_ticket = self.create_ticket(
            assigned_to=self.other_expert,
            title='Another expert ticket',
        )
        self.client.force_authenticate(user=self.expert)

        list_response = self.client.get(reverse('ticket-list'))
        update_response = self.client.patch(
            self.ticket_detail_url(assigned_ticket),
            {'status': Ticket.Status.IN_PROGRESS},
            format='json',
        )
        other_response = self.client.get(self.ticket_detail_url(unassigned_ticket))

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item['id'] for item in list_response.data},
            {str(assigned_ticket.id)},
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['status'], Ticket.Status.IN_PROGRESS)
        self.assertEqual(other_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_expert_cannot_edit_ticket_fields_other_than_status(self):
        ticket = self.create_ticket(assigned_to=self.expert)
        self.client.force_authenticate(user=self.expert)

        response = self.client.patch(
            self.ticket_detail_url(ticket),
            {'description': 'Changed by an expert.'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        ticket.refresh_from_db()
        self.assertEqual(
            ticket.description,
            'Ticket used for access-control tests.',
        )

    def test_admin_can_view_all_tickets_and_assign_an_expert(self):
        customer_ticket = self.create_ticket()
        other_ticket = self.create_ticket(
            customer=self.other_customer,
            title='Other customer ticket',
        )
        self.client.force_authenticate(user=self.admin)

        list_response = self.client.get(reverse('ticket-list'))
        assign_response = self.client.patch(
            self.ticket_detail_url(customer_ticket),
            {'assigned_to': self.expert.id},
            format='json',
        )

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item['id'] for item in list_response.data},
            {str(customer_ticket.id), str(other_ticket.id)},
        )
        self.assertEqual(assign_response.status_code, status.HTTP_200_OK)
        customer_ticket.refresh_from_db()
        self.assertEqual(customer_ticket.assigned_to, self.expert)

    def test_admin_cannot_assign_ticket_to_a_customer(self):
        ticket = self.create_ticket()
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.ticket_detail_url(ticket),
            {'assigned_to': self.other_customer.id},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        ticket.refresh_from_db()
        self.assertIsNone(ticket.assigned_to)

    def test_status_changes_set_and_clear_lifecycle_timestamps(self):
        ticket = self.create_ticket(assigned_to=self.expert)
        self.client.force_authenticate(user=self.expert)
        detail_url = self.ticket_detail_url(ticket)

        resolved_response = self.client.patch(
            detail_url,
            {'status': Ticket.Status.RESOLVED},
            format='json',
        )
        self.assertEqual(resolved_response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        resolved_at = ticket.resolved_at
        self.assertIsNotNone(resolved_at)
        self.assertIsNone(ticket.closed_at)

        closed_response = self.client.patch(
            detail_url,
            {'status': Ticket.Status.CLOSED},
            format='json',
        )
        self.assertEqual(closed_response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.resolved_at, resolved_at)
        self.assertIsNotNone(ticket.closed_at)

        reopened_response = self.client.patch(
            detail_url,
            {'status': Ticket.Status.IN_PROGRESS},
            format='json',
        )
        self.assertEqual(reopened_response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertIsNone(ticket.resolved_at)
        self.assertIsNone(ticket.closed_at)


class TicketAdminTests(APITestCase):
    def test_assigned_to_field_only_lists_experts(self):
        expert = User.objects.create_user(
            username='expert-choice',
            password='ExpertPass9!',
            role=User.Role.EXPERT,
        )
        User.objects.create_user(
            username='customer-choice',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        admin_user = User.objects.create_superuser(
            username='site-admin',
            email='admin@example.com',
            password='AdminPass9!',
        )
        request = RequestFactory().get('/admin/tickets/ticket/add/')
        request.user = admin_user
        model_admin = TicketAdmin(Ticket, admin.site)

        form = model_admin.get_form(request)()
        assigned_to_ids = set(
            form.fields['assigned_to'].queryset.values_list('pk', flat=True)
        )

        self.assertEqual(assigned_to_ids, {expert.id})


class CategoryAPITests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='category-customer',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        self.admin = User.objects.create_user(
            username='category-admin',
            password='AdminPass9!',
            role=User.Role.ADMIN,
        )
        self.active_category = Category.objects.create(name='Active')
        self.inactive_category = Category.objects.create(
            name='Inactive',
            is_active=False,
        )

    def test_only_admins_can_see_inactive_categories(self):
        self.client.force_authenticate(user=self.customer)
        customer_response = self.client.get(reverse('category-list'))

        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.get(reverse('category-list'))

        self.assertEqual(customer_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item['id'] for item in customer_response.data},
            set(
                Category.objects.filter(is_active=True)
                .values_list('id', flat=True)
            ),
        )
        self.assertEqual(admin_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item['id'] for item in admin_response.data},
            set(Category.objects.values_list('id', flat=True)),
        )

    def test_admin_role_can_manage_categories(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse('category-list'),
            {'name': 'New category', 'is_active': True},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
