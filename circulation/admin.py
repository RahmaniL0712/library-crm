from django.contrib import admin
from .models import Loan, Reservation

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ('book_copy', 'member', 'loan_date', 'due_date', 'return_date')
    search_fields = ('book_copy', 'member')
    list_filter = ('member',)
    ordering = ('loan_date', 'due_date', 'return_date', 'member')

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('book', 'member', 'reservation_date')
    search_fields = ('book', 'member')
    list_filter = ('member',)
    ordering = ('reservation_date', 'member')