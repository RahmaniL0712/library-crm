from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm

from .models import LibraryUser


class LibraryUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = LibraryUser
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'status')


@admin.register(LibraryUser)
class LibraryUserAdmin(UserAdmin):
    add_form = LibraryUserCreationForm
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'email', 'first_name', 'last_name',
                'role', 'status', 'password1', 'password2',
            ),
        }),
    )
    fieldsets = UserAdmin.fieldsets + (
        ('Library details', {
            'fields': ('role', 'status', 'phone', 'address', 'date_of_birth'),
        }),
    )
    list_display = ('email', 'username', 'first_name', 'last_name', 'role', 'status')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    list_filter = UserAdmin.list_filter + ('role', 'status')
    ordering = ('username',)
