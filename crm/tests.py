from datetime import date

from django.test import TestCase
from django.urls import reverse

from authentication.models import LibraryUser, Role, Status
from catalog.models import Area, Book, BookCopy, Genre, Section, Shelf
from circulation.models import Loan, Reservation

from .models import Fine, FineStatus, Member, Payment, PaymentStatus, PaymentType


class MemberDashboardTests(TestCase):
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
        self.member = Member.objects.create(
            library_user=self.user,
            card_number='CARD-ADA',
        )
        self.area = Area.objects.create(name='Ground floor')
        self.section = Section.objects.create(name='Fiction', area=self.area)
        self.shelf = Shelf.objects.create(name='A1', section=self.section)
        self.current_book = self._book('Current title', '111')
        self.returned_book = self._book('Returned title', '222')

        Loan.objects.create(
            member=self.member,
            book_copy=self._copy(self.current_book, 'COPY-1'),
            loan_date=date(2026, 1, 2),
            due_date=date(2026, 1, 16),
        )
        Loan.objects.create(
            member=self.member,
            book_copy=self._copy(self.returned_book, 'COPY-2'),
            loan_date=date(2025, 12, 1),
            due_date=date(2025, 12, 15),
            return_date=date(2025, 12, 10),
        )
        Reservation.objects.create(
            member=self.member,
            book=self.current_book,
            reservation_date=date(2026, 1, 3),
        )
        Fine.objects.create(member=self.member, amount=25, status=FineStatus.PENDING)
        Payment.objects.create(
            member=self.member,
            payment_id='PAY-1',
            payment_date=date(2026, 1, 4),
            amount=25,
            status=PaymentStatus.PENDING,
            payment_type=PaymentType.LOAN_FINE,
        )
        self.client.force_login(self.user)

    def _book(self, title, isbn):
        return Book.objects.create(
            title=title,
            publication_date=date(2020, 1, 1),
            isbn=isbn,
            genre=Genre.FICTION,
        )

    def _copy(self, book, serial):
        return BookCopy.objects.create(
            book=book,
            copy_serial_number=serial,
            status='loaned',
            shelf=self.shelf,
        )

    def test_profile_shows_member_activity_and_navigation(self):
        response = self.client.get(reverse('crm_home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Currently loaned')
        self.assertContains(response, 'Reserved books')
        self.assertContains(response, 'Fines due')
        self.assertContains(response, 'Payments pending')
        self.assertContains(response, 'First name')
        self.assertContains(response, 'Ada')
        self.assertContains(response, 'Last name')
        self.assertContains(response, 'Lovelace')
        self.assertContains(response, 'CARD-ADA')
        self.assertContains(response, 'href="/crm/loans/"')
        self.assertContains(response, 'href="/crm/fines-payments/"')
        self.assertContains(response, 'href="/catalog/"')

    def test_locations_sidebar_link_is_limited_to_staff_roles(self):
        response = self.client.get(reverse('crm_home'))
        self.assertNotContains(response, 'href="/catalog/locations/"')

        self.user.role = Role.STAFF
        self.user.save(update_fields=['role'])
        response = self.client.get(reverse('crm_home'))
        self.assertContains(response, 'href="/catalog/locations/">Locations</a>')

    def test_loans_page_lists_current_and_returned_loans(self):
        response = self.client.get(reverse('crm_loans'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Current title')
        self.assertContains(response, 'Returned title')
        self.assertContains(response, 'On loan')
        self.assertContains(response, 'Returned')

    def test_fines_and_payments_page_lists_account_records(self):
        response = self.client.get(reverse('crm_fines'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'PAY-1')
        self.assertContains(response, '25')
        self.assertContains(response, 'Pending')

    def test_dashboard_sections_require_login(self):
        self.client.logout()

        for route_name in ('crm_home', 'crm_loans', 'crm_fines'):
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(route_name))
                self.assertRedirects(
                    response,
                    f"{reverse('login')}?next={reverse(route_name)}",
                )
