from django.db import models
from django.contrib.auth.models import AbstractUser

class Status(models.TextChoices):
    ACTIVE = 'active'
    INACTIVE = 'inactive'
    BLOCKED = 'blocked'

class Role(models.TextChoices):
    ADMIN = 'admin'
    LIBRARIAN = 'librarian'
    STAFF = 'staff'
    MEMBER = 'member'

class LibraryUser(AbstractUser):
    username = models.CharField(max_length=255, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=255, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    role = models.CharField(max_length=255, choices=Role.choices)
    status = models.CharField(max_length=255, choices=Status.choices, default=Status.ACTIVE)
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name', 'role', 'status']
    def __str__(self):
        return self.username

