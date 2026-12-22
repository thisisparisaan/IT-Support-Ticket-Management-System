from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class CustomerRegistrationTests(APITestCase):
    def setUp(self):
        self.url = '/api/register/'
        self.payload = {
            'username': 'newcustomer',
            'email': 'customer@example.com',
            'password': 'SafePassword9!',
        }

    def test_registration_creates_customer_with_hashed_password(self):
        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='newcustomer')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertTrue(user.check_password(self.payload['password']))
        self.assertNotIn('password', response.data)

    def test_registration_cannot_set_privileged_role(self):
        payload = {**self.payload, 'role': User.Role.ADMIN}

        response = self.client.post(self.url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='newcustomer')
        self.assertEqual(user.role, User.Role.CUSTOMER)

    def test_registration_rejects_duplicate_username(self):
        User.objects.create_user(
            username=self.payload['username'],
            password=self.payload['password'],
        )

        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
