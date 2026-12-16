import csv
from io import StringIO
from datetime import timedelta

from django.contrib import admin
from django.test import TestCase
from django.test.client import RequestFactory
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from authentication.models import LibraryUser, Role, Status
from circulation.models import Loan, Reservation
from crm.models import Member

from .models import Area, Author, Book, BookCopy, BookCopyStatus, Genre, Section, Shelf


class CatalogAdminCsvExportTests(TestCase):
    def test_all_catalog_model_admins_include_csv_export_action(self):
        for model in (Author, Book, Area, Section, Shelf, BookCopy):
            with self.subTest(model=model.__name__):
                model_admin = admin.site._registry[model]
                self.assertTrue(callable(model_admin.export_as_csv))

    def test_book_csv_export_includes_related_authors_and_cover_path(self):
        from .admin import BookAdmin

        author = Author.objects.create(first_name='Ursula', last_name='Le Guin')
        book = Book.objects.create(
            title='A Wizard of Earthsea',
            publication_date='1968-11-01',
            isbn='9780547773742',
            genre=Genre.FICTION,
            cover='covers/earthsea.jpg',
        )
        book.authors.add(author)
        model_admin = BookAdmin(Book, admin.site)

        response = model_admin.export_as_csv(
            RequestFactory().get('/admin/catalog/book/'),
            Book.objects.filter(pk=book.pk),
        )
        rows = list(csv.reader(StringIO(response.content.decode('utf-8'))))

        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="book.csv"')
        self.assertIn('title', rows[0])
        self.assertIn('authors', rows[0])
        self.assertIn('cover', rows[0])
        exported_row = rows[1]
        self.assertIn('A Wizard of Earthsea', exported_row)
        self.assertIn('Ursula Le Guin', exported_row)
        self.assertIn('covers/earthsea.jpg', exported_row)


class CatalogPageTests(TestCase):
    def test_catalog_page_lists_books_and_authors(self):
        author = Author.objects.create(first_name='Ursula', last_name='Le Guin')
        book = Book.objects.create(
            title='A Wizard of Earthsea',
            publication_date='1968-11-01',
            isbn='9780547773742',
            genre=Genre.FICTION,
            cover='covers/earthsea.jpg',
        )
        book.authors.add(author)
        user = LibraryUser.objects.create_user(
            username='catalog-reader',
            email='catalog-reader@example.com',
            password='library-pass-123',
            first_name='Catalog',
            last_name='Reader',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )
        Member.objects.create(library_user=user, card_number='CARD-CATALOG')
        self.client.force_login(user)

        response = self.client.get(reverse('catalog_home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A Wizard of Earthsea')
        self.assertContains(response, 'Ursula Le Guin')
        self.assertContains(response, '/media/covers/earthsea.jpg')
        self.assertContains(response, 'Currently unavailable')
        self.assertContains(response, 'Reserve')

    def test_catalog_filters_by_multiple_authors_and_genres(self):
        first_author = Author.objects.create(first_name='Ursula', last_name='Le Guin')
        second_author = Author.objects.create(first_name='Octavia', last_name='Butler')
        matching_book = Book.objects.create(
            title='A Wizard of Earthsea',
            publication_date='1968-11-01',
            isbn='9780547773742',
            genre=Genre.FICTION,
        )
        matching_book.authors.add(first_author, second_author)
        other_author_book = Book.objects.create(
            title='Kindred',
            publication_date='1968-06-01',
            isbn='9780807083697',
            genre=Genre.FICTION,
        )
        other_author_book.authors.add(second_author)
        other_genre_book = Book.objects.create(
            title='A Poetry Collection',
            publication_date='1968-01-01',
            isbn='9780000000003',
            genre=Genre.POETRY,
        )
        other_genre_book.authors.add(first_author)
        wrong_genre_book = Book.objects.create(
            title='A History Book',
            publication_date='1968-02-01',
            isbn='9780000000006',
            genre=Genre.HISTORY,
        )
        wrong_genre_book.authors.add(first_author)
        wrong_year_book = Book.objects.create(
            title='A Newer Book',
            publication_date='1969-01-01',
            isbn='9780000000007',
            genre=Genre.FICTION,
        )
        wrong_year_book.authors.add(first_author)

        area = Area.objects.create(name='Main floor')
        section = Section.objects.create(name='Fiction', area=area)
        shelf = Shelf.objects.create(name='A1', section=section)
        for book in (
            matching_book,
            other_author_book,
            other_genre_book,
            wrong_genre_book,
            wrong_year_book,
        ):
            BookCopy.objects.create(
                book=book,
                copy_serial_number=f'COPY-{book.pk}',
                status=BookCopyStatus.AVAILABLE,
                shelf=shelf,
            )

        response = self.client.get(reverse('catalog_home'), {
            'author': [first_author.pk, second_author.pk],
            'availability': 'available',
            'genre': [Genre.FICTION, Genre.POETRY],
            'year': '1968',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<dialog class="catalog-dialog" id="author-dialog"', html=False)
        self.assertContains(response, '<dialog class="catalog-dialog" id="genre-dialog"', html=False)
        self.assertContains(response, 'aria-label="Close author filter"', html=False)
        self.assertContains(response, 'aria-label="Close genre filter"', html=False)
        self.assertContains(response, 'id="author-search" type="search"', html=False)
        self.assertContains(response, 'id="genre-search" type="search"', html=False)
        self.assertContains(response, 'No matching authors found.')
        self.assertContains(response, 'No matching genres found.')
        self.assertContains(
            response,
            f'name="author" value="{first_author.pk}" checked',
            html=False,
        )
        self.assertContains(
            response,
            f'name="genre" value="{Genre.FICTION}" checked',
            html=False,
        )
        self.assertCountEqual(
            [book.pk for book in response.context['books']],
            [matching_book.pk, other_author_book.pk, other_genre_book.pk],
        )

    def test_catalog_can_sort_by_author_availability_genre_and_year(self):
        later_author = Author.objects.create(first_name='Zora', last_name='Neale Hurston')
        earlier_author = Author.objects.create(first_name='Alice', last_name='Walker')
        available_book = Book.objects.create(
            title='Available book',
            publication_date='1990-01-01',
            isbn='9780000000004',
            genre=Genre.POETRY,
        )
        available_book.authors.add(later_author)
        available_book.authors.add(earlier_author)
        unavailable_book = Book.objects.create(
            title='Unavailable book',
            publication_date='1980-01-01',
            isbn='9780000000005',
            genre=Genre.FICTION,
        )
        unavailable_book.authors.add(earlier_author)
        area = Area.objects.create(name='Main floor')
        section = Section.objects.create(name='Fiction', area=area)
        shelf = Shelf.objects.create(name='A1', section=section)
        BookCopy.objects.create(
            book=available_book,
            copy_serial_number='COPY-AVAILABLE',
            status=BookCopyStatus.AVAILABLE,
            shelf=shelf,
        )

        for sort, expected_order in (
            ('author', [available_book.pk, unavailable_book.pk]),
            ('availability', [available_book.pk, unavailable_book.pk]),
            ('genre', [unavailable_book.pk, available_book.pk]),
            ('year', [unavailable_book.pk, available_book.pk]),
        ):
            with self.subTest(sort=sort):
                response = self.client.get(reverse('catalog_home'), {'sort': sort})
                self.assertEqual(
                    [book.pk for book in response.context['books']],
                    expected_order,
                )
                if sort == 'author':
                    self.assertContains(response, 'Available (1 copy)')


class CatalogCirculationTests(TestCase):
    def setUp(self):
        self.user = LibraryUser.objects.create_user(
            username='reader',
            email='reader@example.com',
            password='library-pass-123',
            first_name='Read',
            last_name='Er',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )
        self.member = Member.objects.create(
            library_user=self.user,
            card_number='CARD-READER',
        )
        self.area = Area.objects.create(name='Ground floor')
        self.section = Section.objects.create(name='Fiction', area=self.area)
        self.shelf = Shelf.objects.create(name='A1', section=self.section)
        self.book = Book.objects.create(
            title='A Borrowable Book',
            publication_date='2020-01-01',
            isbn='9780000000002',
            genre=Genre.FICTION,
        )
        self.client.force_login(self.user)
        self.url = reverse('catalog_circulate', args=(self.book.pk,))

    def test_available_book_card_shows_status_and_loan_button(self):
        BookCopy.objects.create(
            book=self.book,
            copy_serial_number='COPY-AVAILABLE',
            status=BookCopyStatus.AVAILABLE,
            shelf=self.shelf,
        )

        response = self.client.get(reverse('catalog_home'))

        self.assertContains(response, 'Available (1 copy)')
        self.assertContains(response, 'name="action" value="loan"')
        self.assertContains(response, '>Loan</button>')

    def test_available_copy_can_be_loaned_for_two_weeks(self):
        copy = BookCopy.objects.create(
            book=self.book,
            copy_serial_number='COPY-AVAILABLE',
            status=BookCopyStatus.AVAILABLE,
            shelf=self.shelf,
        )

        response = self.client.post(self.url, {'action': 'loan'})

        self.assertRedirects(response, reverse('catalog_home'))
        copy.refresh_from_db()
        self.assertEqual(copy.status, BookCopyStatus.LOANED)
        loan = Loan.objects.get(book_copy=copy, member=self.member)
        self.assertEqual(loan.due_date - loan.loan_date, timedelta(days=14))

    def test_unavailable_book_can_be_reserved(self):
        response = self.client.post(self.url, {'action': 'reserve'})

        self.assertRedirects(response, reverse('catalog_home'))
        self.assertTrue(Reservation.objects.filter(
            book=self.book,
            member=self.member,
        ).exists())

    def test_member_cannot_reserve_while_a_copy_is_available(self):
        BookCopy.objects.create(
            book=self.book,
            copy_serial_number='COPY-AVAILABLE',
            status=BookCopyStatus.AVAILABLE,
            shelf=self.shelf,
        )

        response = self.client.post(self.url, {'action': 'reserve'}, follow=True)

        self.assertContains(response, 'loan it instead of reserving')
        self.assertFalse(Reservation.objects.filter(book=self.book).exists())

    def test_member_can_return_their_copy_and_loan_history_shows_return_date(self):
        today = timezone.localdate()
        copy = BookCopy.objects.create(
            book=self.book,
            copy_serial_number='COPY-LOANED',
            status=BookCopyStatus.LOANED,
            shelf=self.shelf,
        )
        loan = Loan.objects.create(
            book_copy=copy,
            member=self.member,
            loan_date=today - timedelta(days=3),
            due_date=today + timedelta(days=11),
        )

        catalog_response = self.client.get(reverse('catalog_home'))
        self.assertContains(catalog_response, 'name="action" value="return"')
        self.assertContains(catalog_response, '>Return</button>')

        response = self.client.post(self.url, {'action': 'return'})

        self.assertRedirects(response, reverse('catalog_home'))
        loan.refresh_from_db()
        copy.refresh_from_db()
        self.assertEqual(loan.return_date, today)
        self.assertEqual(copy.status, BookCopyStatus.AVAILABLE)

        loans_response = self.client.get(reverse('crm_loans'))
        self.assertContains(loans_response, date_format(today, 'M j, Y'))
        self.assertContains(loans_response, 'Returned')

    def test_member_cannot_return_another_members_copy(self):
        other_user = LibraryUser.objects.create_user(
            username='another-reader',
            email='another-reader@example.com',
            password='library-pass-123',
            first_name='Another',
            last_name='Reader',
            role=Role.MEMBER,
            status=Status.ACTIVE,
        )
        other_member = Member.objects.create(
            library_user=other_user,
            card_number='CARD-OTHER',
        )
        copy = BookCopy.objects.create(
            book=self.book,
            copy_serial_number='COPY-OTHER',
            status=BookCopyStatus.LOANED,
            shelf=self.shelf,
        )
        loan = Loan.objects.create(
            book_copy=copy,
            member=other_member,
            loan_date=timezone.localdate(),
            due_date=timezone.localdate() + timedelta(days=14),
        )

        response = self.client.post(self.url, {'action': 'return'}, follow=True)

        self.assertContains(response, 'You do not have an active loan')
        loan.refresh_from_db()
        copy.refresh_from_db()
        self.assertIsNone(loan.return_date)
        self.assertEqual(copy.status, BookCopyStatus.LOANED)


class LocationManagementTests(TestCase):
    def setUp(self):
        self.user = LibraryUser.objects.create_user(
            username='librarian',
            email='librarian@example.com',
            password='library-pass-123',
            first_name='Lee',
            last_name='Librarian',
            role=Role.LIBRARIAN,
            status=Status.ACTIVE,
        )
        self.client.force_login(self.user)
        self.url = reverse('catalog_locations')

    def test_staff_roles_can_open_locations_but_members_cannot(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Manage locations')
        self.assertContains(response, 'Areas')
        self.assertContains(response, 'Sections')
        self.assertContains(response, 'Shelves')

        for role in (Role.ADMIN, Role.STAFF):
            with self.subTest(role=role):
                self.user.role = role
                self.user.save(update_fields=['role'])
                self.assertEqual(self.client.get(self.url).status_code, 200)

        self.user.role = Role.MEMBER
        self.user.save(update_fields=['role'])
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(
            self.client.post(self.url, {'action': 'create_area', 'name': 'Blocked'}).status_code,
            403,
        )

    def test_area_section_and_shelf_can_be_created_edited_and_deleted(self):
        response = self.client.post(self.url, {
            'action': 'create_area',
            'name': 'Main floor',
        })
        self.assertRedirects(response, self.url)
        area = Area.objects.get(name='Main floor')

        self.client.post(self.url, {
            'action': 'edit_area',
            'location_id': area.pk,
            'name': 'Upper floor',
        })
        area.refresh_from_db()
        self.assertEqual(area.name, 'Upper floor')

        response = self.client.post(self.url, {
            'action': 'create_section',
            'name': 'Fiction',
            'area': area.pk,
        })
        self.assertRedirects(response, self.url)
        section = Section.objects.get(name='Fiction')

        self.client.post(self.url, {
            'action': 'edit_section',
            'location_id': section.pk,
            'name': 'Modern fiction',
            'area': area.pk,
        })
        section.refresh_from_db()
        self.assertEqual(section.name, 'Modern fiction')

        response = self.client.post(self.url, {
            'action': 'create_shelf',
            'name': 'A1',
            'section': section.pk,
        })
        self.assertRedirects(response, self.url)
        shelf = Shelf.objects.get(name='A1')

        self.client.post(self.url, {
            'action': 'edit_shelf',
            'location_id': shelf.pk,
            'name': 'A2',
            'section': section.pk,
        })
        shelf.refresh_from_db()
        self.assertEqual(shelf.name, 'A2')

        response = self.client.post(self.url, {
            'action': 'delete_shelf',
            'location_id': shelf.pk,
        })
        self.assertRedirects(response, self.url)
        self.assertFalse(Shelf.objects.filter(pk=shelf.pk).exists())

        self.client.post(self.url, {
            'action': 'delete_section',
            'location_id': section.pk,
        })
        self.client.post(self.url, {
            'action': 'delete_area',
            'location_id': area.pk,
        })
        self.assertFalse(Section.objects.filter(pk=section.pk).exists())
        self.assertFalse(Area.objects.filter(pk=area.pk).exists())

    def test_location_deletion_preserves_nested_locations_and_book_copies(self):
        area = Area.objects.create(name='Main floor')
        section = Section.objects.create(name='Fiction', area=area)
        shelf = Shelf.objects.create(name='A1', section=section)
        book = Book.objects.create(
            title='A Book',
            publication_date='2020-01-01',
            isbn='9780000000001',
            genre=Genre.FICTION,
        )
        copy = BookCopy.objects.create(
            book=book,
            copy_serial_number='COPY-1',
            status='available',
            shelf=shelf,
        )

        response = self.client.post(self.url, {
            'action': 'delete_area',
            'location_id': area.pk,
        }, follow=True)
        self.assertContains(response, 'Remove child sections before deleting this area')
        self.assertTrue(Area.objects.filter(pk=area.pk).exists())

        response = self.client.post(self.url, {
            'action': 'delete_shelf',
            'location_id': shelf.pk,
        }, follow=True)
        self.assertContains(response, 'Move them before deleting the shelf')
        self.assertTrue(Shelf.objects.filter(pk=shelf.pk).exists())
        self.assertTrue(BookCopy.objects.filter(pk=copy.pk).exists())
