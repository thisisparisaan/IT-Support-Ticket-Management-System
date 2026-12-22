from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from support.models import TicketComment
from tickets.models import Category, Ticket


User = get_user_model()


class WebFlowTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='customer',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        self.expert = User.objects.create_user(
            username='expert',
            password='ExpertPass9!',
            role=User.Role.EXPERT,
        )
        self.other_customer = User.objects.create_user(
            username='other-customer',
            password='CustomerPass9!',
            role=User.Role.CUSTOMER,
        )
        self.admin = User.objects.create_user(
            username='admin',
            password='AdminPass9!',
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name='General')

    def create_ticket(self, customer=None, assigned_to=None):
        return Ticket.objects.create(
            customer=customer or self.customer,
            title='Email access issue',
            description='I cannot access my email.',
            category=self.category,
            assigned_to=assigned_to,
        )

    def test_signed_out_dashboard_redirects_to_web_login(self):
        response = self.client.get(reverse('web:dashboard'))

        self.assertRedirects(
            response,
            f"{reverse('web:login')}?next={reverse('web:dashboard')}",
        )

    def test_login_requires_the_matching_employee_or_expert_account_type(self):
        response = self.client.get(reverse('web:login'))
        self.assertContains(response, 'Employee')
        self.assertContains(response, 'Expert')

        customer_response = self.client.post(reverse('web:login'), {
            'username': self.customer.username,
            'password': 'CustomerPass9!',
            'account_type': User.Role.CUSTOMER,
        })
        self.assertRedirects(customer_response, reverse('web:dashboard'))
        self.client.logout()

        expert_response = self.client.post(reverse('web:login'), {
            'username': self.expert.username,
            'password': 'ExpertPass9!',
            'account_type': User.Role.EXPERT,
        })
        self.assertRedirects(expert_response, reverse('web:dashboard'))
        self.client.logout()

    def test_login_rejects_mismatched_account_type(self):
        response = self.client.post(reverse('web:login'), {
            'username': self.customer.username,
            'password': 'CustomerPass9!',
            'account_type': User.Role.EXPERT,
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'The selected account type does not match your account.',
        )
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_admin_can_sign_in_using_expert_account_type_and_keeps_admin_access(self):
        response = self.client.post(reverse('web:login'), {
            'username': self.admin.username,
            'password': 'AdminPass9!',
            'account_type': User.Role.EXPERT,
        })

        self.assertRedirects(response, reverse('web:dashboard'))
        self.assertEqual(
            int(self.client.session['_auth_user_id']),
            self.admin.id,
        )

    def test_persian_language_choice_is_remembered_and_rtl(self):
        response = self.client.post(
            reverse('set_language'),
            {'language': 'fa', 'next': reverse('web:login')},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="fa" dir="rtl"')
        self.assertContains(response, 'سامانه پشتیبانی')
        self.assertContains(response, 'ورود')

        register_response = self.client.get(reverse('web:register'))
        self.assertContains(register_response, 'lang="fa" dir="rtl"')
        self.assertContains(register_response, 'ساخت حساب')

    def test_language_switch_rejects_unsupported_language(self):
        response = self.client.post(
            reverse('set_language'),
            {'language': 'xx', 'next': reverse('web:login')},
        )

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('django_language', response.cookies)

    def test_persian_ticket_detail_translates_status_and_comment_form(self):
        ticket = self.create_ticket()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('set_language'),
            {'language': 'fa', 'next': reverse('web:login')},
        )

        response = self.client.get(
            reverse('web:ticket-detail', kwargs={'ticket_id': ticket.id}),
        )

        self.assertContains(response, 'وضعیت')
        self.assertContains(response, 'باز')
        self.assertContains(response, 'placeholder="پاسخ خود را بنویسید..."')

    def test_customer_can_register_with_hashed_password(self):
        response = self.client.post(reverse('web:register'), {
            'username': 'new-customer',
            'email': 'new@example.com',
            'first_name': 'New',
            'last_name': 'Customer',
            'password': 'Wombat!Cobalt47',
            'password_confirm': 'Wombat!Cobalt47',
        })

        self.assertRedirects(response, reverse('web:dashboard'))
        user = User.objects.get(username='new-customer')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertTrue(user.check_password('Wombat!Cobalt47'))

    def test_customer_can_create_ticket_and_add_comment(self):
        self.client.force_login(self.customer)

        create_response = self.client.post(reverse('web:ticket-create'), {
            'title': 'Email access issue',
            'description': 'I cannot access my email.',
            'category': self.category.id,
            'priority': Ticket.Priority.HIGH,
        })
        ticket = Ticket.objects.get(title='Email access issue')
        detail_url = reverse('web:ticket-detail', kwargs={'ticket_id': ticket.id})
        comment_response = self.client.post(
            detail_url,
            {'body': 'I have added more details.'},
        )

        self.assertRedirects(create_response, detail_url)
        self.assertRedirects(comment_response, detail_url)
        self.assertEqual(ticket.customer, self.customer)
        self.assertEqual(ticket.status, Ticket.Status.OPEN)
        self.assertEqual(TicketComment.objects.get().author, self.customer)

    def test_customer_can_choose_from_seeded_active_it_categories(self):
        inactive_category = Category.objects.create(
            name='Inactive category',
            is_active=False,
        )
        self.client.force_login(self.customer)

        response = self.client.get(reverse('web:ticket-create'))

        self.assertEqual(response.status_code, 200)
        category_field = response.context['form'].fields['category']
        category_names = set(
            category_field.queryset.values_list('name', flat=True)
        )
        expected_categories = {
            'Hardware & Equipment',
            'Software & Applications',
            'Network & Wi-Fi',
            'Email & Calendar',
            'Accounts & Access',
            'Printers & Peripherals',
            'Mobile Devices & Telephony',
            'Security & Phishing',
            'Files & Data Storage',
            'New Employee Setup',
            'Business Systems',
            'Other / General Support',
        }

        self.assertTrue(expected_categories.issubset(category_names))
        self.assertNotIn(inactive_category.name, category_names)
        self.assertContains(response, 'Choose a category')

    def test_dashboard_only_shows_current_users_tickets(self):
        own_ticket = self.create_ticket()
        self.create_ticket(customer=self.other_customer)
        self.client.force_login(self.customer)

        response = self.client.get(reverse('web:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['tickets']), [own_ticket])

    def test_expert_can_update_assigned_ticket_status(self):
        ticket = self.create_ticket(assigned_to=self.expert)
        self.client.force_login(self.expert)
        detail_url = reverse('web:ticket-detail', kwargs={'ticket_id': ticket.id})

        response = self.client.post(
            reverse('web:ticket-status', kwargs={'ticket_id': ticket.id}),
            {'status': Ticket.Status.RESOLVED},
        )

        self.assertRedirects(response, detail_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.RESOLVED)
        self.assertIsNotNone(ticket.resolved_at)

    def test_customer_cannot_view_another_users_ticket(self):
        ticket = self.create_ticket(customer=self.other_customer)
        self.client.force_login(self.customer)

        response = self.client.get(
            reverse('web:ticket-detail', kwargs={'ticket_id': ticket.id}),
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_assign_ticket_to_an_expert(self):
        ticket = self.create_ticket()
        self.client.force_login(self.admin)
        detail_url = reverse('web:ticket-detail', kwargs={'ticket_id': ticket.id})

        response = self.client.post(
            reverse('web:ticket-assign', kwargs={'ticket_id': ticket.id}),
            {'assigned_to': self.expert.id},
        )

        self.assertRedirects(response, detail_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.assigned_to, self.expert)

    def test_admin_can_view_category_management(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('web:category-management'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Manage ticket categories')
        self.assertContains(response, self.category.name)
        self.assertContains(response, 'Delete')

    def test_non_admin_cannot_manage_categories(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse('web:category-management'))

        self.assertEqual(response.status_code, 403)

    def test_admin_can_delete_unused_category(self):
        category = Category.objects.create(name='Unused category')
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse('web:category-delete', kwargs={'category_id': category.id}),
        )

        self.assertRedirects(response, reverse('web:category-management'))
        self.assertFalse(Category.objects.filter(pk=category.id).exists())

    def test_admin_cannot_delete_category_used_by_tickets(self):
        ticket = self.create_ticket()
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'web:category-delete',
                kwargs={'category_id': self.category.id},
            ),
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Category.objects.filter(pk=self.category.id).exists())
        ticket.refresh_from_db()
        self.assertEqual(ticket.category, self.category)
        self.assertContains(response, 'This category is used by existing tickets')

    def test_admin_can_deactivate_category(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'web:category-status',
                kwargs={'category_id': self.category.id},
            ),
            {'is_active': 'false'},
        )

        self.assertRedirects(response, reverse('web:category-management'))
        self.category.refresh_from_db()
        self.assertFalse(self.category.is_active)
