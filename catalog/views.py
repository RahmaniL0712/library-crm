from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import CharField, Count, Exists, Min, OuterRef, Q, Value
from django.db.models.functions import Concat
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from authentication.models import Role
from circulation.models import Loan, Reservation
from crm.models import Member

from .forms import AreaForm, SectionForm, ShelfForm
from .models import Area, Author, Book, BookCopy, BookCopyStatus, Genre, Section, Shelf

LOCATION_MANAGER_ROLES = (Role.ADMIN, Role.LIBRARIAN, Role.STAFF)
LOAN_PERIOD_DAYS = 14


def home(request):
    books = Book.objects.prefetch_related('authors').annotate(
        available_copy_count=Count(
            'bookcopy',
            filter=Q(bookcopy__status=BookCopyStatus.AVAILABLE),
            distinct=True,
        )
    )

    authors = Author.objects.order_by('last_name', 'first_name')
    genres = Genre.choices
    years = list(
        Book.objects.dates('publication_date', 'year', order='DESC')
    )
    selected_authors = request.GET.getlist('author')
    selected_availability = request.GET.get('availability', '')
    selected_genres = request.GET.getlist('genre')
    selected_year = request.GET.get('year', '')
    selected_sort = request.GET.get('sort', 'title')

    author_ids = {str(author.pk) for author in authors}
    genre_values = {value for value, _ in genres}
    year_values = {str(year.year) for year in years}

    selected_authors = [
        author_id for author_id in selected_authors if author_id in author_ids
    ]
    if selected_authors:
        books = books.filter(authors__pk__in=selected_authors).distinct()
    if selected_availability == 'available':
        books = books.filter(available_copy_count__gt=0)
    elif selected_availability == 'unavailable':
        books = books.filter(available_copy_count=0)
    else:
        selected_availability = ''
    selected_genres = [
        genre for genre in selected_genres if genre in genre_values
    ]
    if selected_genres:
        books = books.filter(genre__in=selected_genres)
    if selected_year in year_values:
        books = books.filter(publication_date__year=selected_year)
    else:
        selected_year = ''

    sort_options = {
        'title': ('title',),
        'author': ('author_sort', 'title'),
        'availability': ('-available_copy_count', 'title'),
        'genre': ('genre', 'title'),
        'year': ('publication_date', 'title'),
    }
    if selected_sort not in sort_options:
        selected_sort = 'title'
    books = books.annotate(
        author_sort=Min(Concat(
            'authors__last_name',
            Value(', '),
            'authors__first_name',
            output_field=CharField(),
        ))
    ).order_by(*sort_options[selected_sort])

    member = None
    if request.user.is_authenticated:
        member = Member.objects.filter(library_user=request.user).first()
    if member is not None:
        books = books.annotate(user_has_active_loan=Exists(
            Loan.objects.filter(
                member=member,
                book_copy__book_id=OuterRef('pk'),
                return_date__isnull=True,
            )
        ))
    return render(request, 'catalog/home.html', {
        'books': books,
        'can_circulate': bool(member and request.user.role == Role.MEMBER),
        'authors': authors,
        'genres': genres,
        'years': years,
        'selected_authors': selected_authors,
        'selected_availability': selected_availability,
        'selected_genres': selected_genres,
        'selected_year': selected_year,
        'selected_sort': selected_sort,
    })


@login_required
def circulate(request, book_id):
    if request.method != 'POST':
        return HttpResponseBadRequest('Circulation actions must use POST.')
    if request.user.role != Role.MEMBER:
        raise PermissionDenied

    member = Member.objects.filter(library_user=request.user).first()
    if member is None:
        raise PermissionDenied

    action = request.POST.get('action')
    if action not in ('loan', 'reserve', 'return'):
        return HttpResponseBadRequest('Invalid circulation action.')

    with transaction.atomic():
        book = get_object_or_404(Book.objects.select_for_update(), pk=book_id)
        if action == 'return':
            loan = Loan.objects.select_for_update().select_related(
                'book_copy'
            ).filter(
                member=member,
                book_copy__book=book,
                return_date__isnull=True,
            ).order_by('loan_date', 'pk').first()
            if loan is None:
                message = 'You do not have an active loan for this book.'
                level = messages.WARNING
            else:
                loan.return_date = timezone.localdate()
                loan.save(update_fields=('return_date', 'updated_at'))
                copy = loan.book_copy
                copy.status = BookCopyStatus.AVAILABLE
                copy.save(update_fields=('status', 'updated_at'))
                message = 'Book returned.'
                level = messages.SUCCESS
        else:
            available_copy = BookCopy.objects.select_for_update().filter(
                book=book,
                status=BookCopyStatus.AVAILABLE,
            ).order_by('pk').first()

            if action == 'loan' and available_copy is not None:
                loan_date = timezone.localdate()
                available_copy.status = BookCopyStatus.LOANED
                available_copy.save(update_fields=('status', 'updated_at'))
                Loan.objects.create(
                    book_copy=available_copy,
                    member=member,
                    loan_date=loan_date,
                    due_date=loan_date + timedelta(days=LOAN_PERIOD_DAYS),
                )
                message = 'Book loaned. It is due in two weeks.'
                level = messages.SUCCESS
            elif action == 'reserve' and available_copy is None:
                Reservation.objects.create(
                    book=book,
                    member=member,
                    reservation_date=timezone.localdate(),
                )
                message = 'Book reserved.'
                level = messages.SUCCESS
            elif action == 'loan':
                message = 'No copies are currently available to loan.'
                level = messages.WARNING
            else:
                message = 'A copy is currently available; loan it instead of reserving.'
                level = messages.WARNING

    messages.add_message(request, level, message)
    return redirect('catalog_home')


@login_required
def locations(request):
    if request.user.role not in LOCATION_MANAGER_ROLES:
        raise PermissionDenied

    bound_form = None
    bound_form_name = None
    editing_location = None

    if request.method == 'POST':
        action = request.POST.get('action')
        location_id = request.POST.get('location_id')

        if action == 'create_area':
            bound_form_name = 'area_form'
            bound_form = AreaForm(request.POST, auto_id='create_area_%s')
        elif action == 'create_section':
            bound_form_name = 'section_form'
            bound_form = SectionForm(request.POST, auto_id='create_section_%s')
        elif action == 'create_shelf':
            bound_form_name = 'shelf_form'
            bound_form = ShelfForm(request.POST, auto_id='create_shelf_%s')
        elif action == 'edit_area':
            area = get_object_or_404(Area, pk=location_id)
            bound_form_name = 'area_form'
            editing_location = ('area', area.pk)
            bound_form = AreaForm(
                request.POST,
                instance=area,
                auto_id=f'edit_area_{area.pk}_%s',
            )
        elif action == 'edit_section':
            section = get_object_or_404(Section, pk=location_id)
            bound_form_name = 'section_form'
            editing_location = ('section', section.pk)
            bound_form = SectionForm(
                request.POST,
                instance=section,
                auto_id=f'edit_section_{section.pk}_%s',
            )
        elif action == 'edit_shelf':
            shelf = get_object_or_404(Shelf, pk=location_id)
            bound_form_name = 'shelf_form'
            editing_location = ('shelf', shelf.pk)
            bound_form = ShelfForm(
                request.POST,
                instance=shelf,
                auto_id=f'edit_shelf_{shelf.pk}_%s',
            )
        elif action == 'delete_area':
            area = get_object_or_404(Area, pk=location_id)
            if area.section_set.exists():
                messages.error(request, 'Remove child sections before deleting this area.')
            else:
                area.delete()
                messages.success(request, 'Area deleted.')
            return redirect('catalog_locations')
        elif action == 'delete_section':
            section = get_object_or_404(Section, pk=location_id)
            if section.shelf_set.exists():
                messages.error(request, 'Remove child shelves before deleting this section.')
            else:
                section.delete()
                messages.success(request, 'Section deleted.')
            return redirect('catalog_locations')
        elif action == 'delete_shelf':
            shelf = get_object_or_404(Shelf, pk=location_id)
            if shelf.bookcopy_set.exists():
                messages.error(request, 'This shelf contains book copies. Move them before deleting the shelf.')
            else:
                shelf.delete()
                messages.success(request, 'Shelf deleted.')
            return redirect('catalog_locations')
        else:
            return HttpResponseBadRequest('Invalid location action.')

        if bound_form.is_valid():
            bound_form.save()
            messages.success(request, 'Location saved.')
            return redirect('catalog_locations')

    areas = Area.objects.order_by('name')
    sections = Section.objects.select_related('area').order_by('area__name', 'name')
    shelves = Shelf.objects.select_related(
        'section__area'
    ).order_by('section__area__name', 'section__name', 'name')

    area_entries = [
        {
            'location': area,
            'form': AreaForm(instance=area, auto_id=f'edit_area_{area.pk}_%s'),
        }
        for area in areas
    ]
    section_entries = [
        {
            'location': section,
            'form': SectionForm(
                instance=section,
                auto_id=f'edit_section_{section.pk}_%s',
            ),
        }
        for section in sections
    ]
    shelf_entries = [
        {
            'location': shelf,
            'form': ShelfForm(
                instance=shelf,
                auto_id=f'edit_shelf_{shelf.pk}_%s',
            ),
        }
        for shelf in shelves
    ]

    if editing_location:
        entries = {
            'area': area_entries,
            'section': section_entries,
            'shelf': shelf_entries,
        }[editing_location[0]]
        for entry in entries:
            if entry['location'].pk == editing_location[1]:
                entry['form'] = bound_form
                break

    area_form = bound_form if bound_form_name == 'area_form' and not editing_location else AreaForm(
        auto_id='create_area_%s'
    )
    section_form = bound_form if bound_form_name == 'section_form' and not editing_location else SectionForm(
        auto_id='create_section_%s'
    )
    shelf_form = bound_form if bound_form_name == 'shelf_form' and not editing_location else ShelfForm(
        auto_id='create_shelf_%s'
    )

    return render(request, 'catalog/locations.html', {
        'area_form': area_form,
        'section_form': section_form,
        'shelf_form': shelf_form,
        'area_entries': area_entries,
        'section_entries': section_entries,
        'shelf_entries': shelf_entries,
    })
