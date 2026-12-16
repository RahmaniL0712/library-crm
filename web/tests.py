from django.test import TestCase

from authentication.models import LibraryUser, Role, Status


class LandingPageTests(TestCase):
    def test_landing_pages_render_with_shared_navigation(self):
        pages = (
            ('/', 'Every story has a place.'),
            ('/about/', 'A living catalog'),
            ('/contact/', 'Start with your library team.'),
        )

        for path, heading in pages:
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertContains(response, 'href="/"')
                self.assertContains(response, 'href="/about/"')
                self.assertContains(response, 'href="/contact/"')
                self.assertNotContains(response, 'href="/catalog/"')
                self.assertContains(response, 'href="/auth/login/"')
                self.assertContains(response, 'librium')
                self.assertNotContains(response, 'Little details, looked after')

    def test_authenticated_home_redirects_to_crm_profile(self):
        user = LibraryUser.objects.create_user(
            username='ada',
            email='ada@example.com',
            password='library-pass-123',
            first_name='Ada',
            last_name='Lovelace',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )
        self.client.force_login(user)

        response = self.client.get('/')
        self.assertRedirects(response, '/crm/')

    def test_authenticated_navigation_shows_profile_and_catalog_only(self):
        user = LibraryUser.objects.create_user(
            username='ada',
            email='ada@example.com',
            password='library-pass-123',
            first_name='Ada',
            last_name='Lovelace',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )
        self.client.force_login(user)

        response = self.client.get('/crm/')

        self.assertContains(response, 'href="/"')
        self.assertContains(response, 'Home</a>')
        self.assertContains(response, 'href="/crm/"')
        self.assertContains(response, 'Profile</a>')
        self.assertContains(response, 'href="/catalog/">Catalog</a>')
        self.assertNotContains(response, 'href="/about/"')
        self.assertNotContains(response, 'href="/contact/"')

        navigation = response.content.decode().split('<nav class="main-nav"', 1)[1].split('</nav>', 1)[0]
        self.assertLess(navigation.index('Home</a>'), navigation.index('Profile</a>'))
        self.assertLess(navigation.index('Profile</a>'), navigation.index('Catalog</a>'))
