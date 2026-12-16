from django.db import models
from authentication.models import LibraryUser

class Member(models.Model):
    library_user = models.ForeignKey(LibraryUser, on_delete=models.CASCADE)
    card_number = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.library_user.first_name} {self.library_user.last_name} - Card: {self.card_number}"

class FineStatus(models.TextChoices):
    PENDING = 'pending'
    PAID = 'paid'
    CANCELLED = 'cancelled'

class Fine(models.Model):
    amount = models.DecimalField(max_digits=10, decimal_places=0)
    status = models.CharField(max_length=255, choices=FineStatus.choices, default=FineStatus.PENDING)
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.member.library_user.first_name} {self.member.library_user.last_name} - Fine: {self.amount}"


class PaymentType(models.TextChoices):
    LOAN_FINE = 'loan_fine'
    OTHER = 'other'

class PaymentStatus(models.TextChoices):
    PENDING = 'pending'
    PAID = 'paid'
    CANCELLED = 'cancelled'

class Payment(models.Model):
    payment_id = models.CharField(max_length=255, unique=True)
    payment_date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=0)
    status = models.CharField(max_length=255, choices=PaymentStatus.choices)
    payment_type = models.CharField(max_length=255, choices=PaymentType.choices, default=PaymentType.OTHER)
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return self.payment_id

class Notification(models.Model):
    notification_id = models.CharField(max_length=255, unique=True)
    notification_subject = models.CharField(max_length=255)
    notification_body = models.TextField()
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.notification_id
