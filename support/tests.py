from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tickets.models import Category, Ticket
from .models import TicketComment


User = get_user_model()


class TicketCommentAccessTests(APITestCase):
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
        self.customer_ticket = Ticket.objects.create(
            customer=self.customer,
            title='Customer ticket',
            description='Issue description.',
            category=self.category,
            assigned_to=self.expert,
        )
        self.other_ticket = Ticket.objects.create(
            customer=self.other_customer,
            title='Other ticket',
            description='Another issue.',
            category=self.category,
        )

    def comments_url(self, ticket):
        return reverse('ticket-comments', kwargs={'ticket_id': ticket.id})

    def test_customer_can_add_and_read_comments_on_their_ticket(self):
        self.client.force_authenticate(user=self.customer)
        url = self.comments_url(self.customer_ticket)

        create_response = self.client.post(
            url,
            {'body': 'I tried restarting the device.'},
            format='json',
        )
        list_response = self.client.get(url)

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_response.data['author'], self.customer.id)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(
            list_response.data[0]['body'],
            'I tried restarting the device.',
        )

    def test_customer_cannot_access_another_customers_comments(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.get(self.comments_url(self.other_ticket))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unassigned_expert_cannot_access_comments(self):
        self.client.force_authenticate(user=self.other_expert)

        response = self.client.get(self.comments_url(self.customer_ticket))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_assigned_expert_and_admin_can_comment(self):
        url = self.comments_url(self.customer_ticket)

        self.client.force_authenticate(user=self.expert)
        expert_response = self.client.post(
            url,
            {'body': 'I am investigating this issue.'},
            format='json',
        )

        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.post(
            self.comments_url(self.other_ticket),
            {'body': 'I will review this ticket.'},
            format='json',
        )

        self.assertEqual(expert_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(admin_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TicketComment.objects.count(), 2)
