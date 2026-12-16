from django.contrib import admin
from .models import Member, Fine, Payment, Notification

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('library_user', 'card_number')
    search_fields = ('library_user__username', 'library_user__first_name', 'library_user__last_name', 'card_number')
    list_filter = ('card_number',)
    ordering = ('card_number',)

@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ('amount', 'status', 'member')
    search_fields = ('amount', 'status', 'member__library_user__first_name', 'member__library_user__last_name')
    list_filter = ('status',)
    ordering = ('amount', 'status')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_id', 'payment_date', 'amount', 'status', 'payment_type', 'member')
    search_fields = ('payment_id', 'payment_date', 'amount', 'status', 'payment_type', 'member__library_user__first_name', 'member__library_user__last_name')
    list_filter = ('payment_date', 'status', 'payment_type')
    ordering = ('payment_date', 'status', 'payment_type')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('notification_id', 'member', 'created_at')
    search_fields = ('notification_id', 'member__library_user__first_name', 'member__library_user__last_name')
    list_filter = ('member',)
    ordering = ('created_at', 'member')