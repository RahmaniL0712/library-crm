import csv

from django.contrib import admin
from django.db import models
from django.http import HttpResponse

from .models import Author, Book, BookCopy, Genre, Area, Section, Shelf


class CsvExportAdminMixin:
    actions = ('export_as_csv',)

    @admin.action(description='Export selected rows as CSV')
    def export_as_csv(self, request, queryset):
        opts = queryset.model._meta
        fields = list(opts.concrete_fields) + list(opts.many_to_many)
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = (
            f'attachment; filename="{opts.model_name}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow([field.verbose_name for field in fields])

        related_fields = [
            field.name
            for field in opts.concrete_fields
            if field.is_relation and field.many_to_one
        ]
        many_to_many_fields = [
            field.name for field in opts.many_to_many
        ]
        rows = queryset.select_related(*related_fields).prefetch_related(
            *many_to_many_fields
        )
        for obj in rows:
            row = []
            for field in fields:
                value = getattr(obj, field.name)
                if field.many_to_many:
                    value = ', '.join(str(item) for item in value.all())
                elif isinstance(field, models.FileField):
                    value = value.name if value else ''
                elif field.is_relation:
                    value = str(value) if value is not None else ''
                row.append(value)
            writer.writerow(row)

        return response


@admin.register(Author)
class AuthorAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('first_name', 'last_name')
    search_fields = ('first_name', 'last_name')
    list_filter = ('first_name', 'last_name')
    ordering = ('first_name', 'last_name')

@admin.register(Book)
class BookAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('title', 'get_authors', 'publication_date', 'isbn', 'genre')
    search_fields = ('title', 'get_authors', 'isbn', 'genre')
    list_filter = ('publication_date', 'genre')
    ordering = ('publication_date', 'genre')

    @admin.display(description='Authors')
    def get_authors(self, obj):
        return ', '.join([f"{author.first_name} {author.last_name}" for author in obj.authors.all()])

@admin.register(Area)
class AreaAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    list_filter = ('name',)
    ordering = ('name',)

@admin.register(Section)
class SectionAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'area',)
    search_fields = ('name', 'area',)
    list_filter = ('area',)
    ordering = ('area', 'name')

@admin.register(Shelf)
class ShelfAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'section')
    search_fields = ('name', 'section')
    list_filter = ('section',)
    ordering = ('section', 'name')

@admin.register(BookCopy)
class BookCopyAdmin(CsvExportAdminMixin, admin.ModelAdmin):
    list_display = ('book', 'copy_serial_number', 'status', 'shelf')
    search_fields = ('book', 'copy_serial_number', 'status', 'shelf')
    list_filter = ('status', 'shelf')
    ordering = ('book', 'copy_serial_number', 'status', 'shelf')