from django.test import TestCase
from django.urls import reverse

from .admin import LibraryUserCreationForm
from .models import LibraryUser, Role, Status


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.user = LibraryUser.objects.create_user(
            username='ada',
            email='ada@example.com',
            password='library-pass-123',
            first_name='Ada',
            last_name='Lovelace',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Log in')
        self.assertContains(response, 'Welcome back to your library profile.')
        self.assertContains(response, 'librium')

    def test_successful_login_redirects_to_crm_home(self):
        response = self.client.post(reverse('login'), {
            'username': 'ada',
            'password': 'library-pass-123',
        })
        self.assertRedirects(response, reverse('crm_home'))

        home = self.client.get(reverse('crm_home'))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, 'Hello, Ada')
        self.assertContains(home, 'Profile')
        self.assertContains(home, 'href="/catalog/"')
        self.assertNotContains(home, 'Workspace')

    def test_admin_creation_form_hashes_password(self):
        password = 'S0me-long-unique-Admin-Password-9031!'
        form = LibraryUserCreationForm(data={
            'username': 'new-member',
            'email': 'new-member@example.com',
            'first_name': 'New',
            'last_name': 'Member',
            'role': Role.MEMBER,
            'status': Status.ACTIVE,
            'password1': password,
            'password2': password,
        })

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()

        self.assertNotEqual(user.password, password)
        self.assertTrue(user.check_password(password))

    def test_inactive_account_cannot_log_in(self):
        self.user.status = Status.BLOCKED
        self.user.save(update_fields=['status'])

        response = self.client.post(reverse('login'), {
            'username': 'ada',
            'password': 'library-pass-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_crm_home_requires_login(self):
        response = self.client.get(reverse('crm_home'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('crm_home')}")

    def test_logout_returns_to_public_home(self):
        self.client.login(username='ada', password='library-pass-123')
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)
