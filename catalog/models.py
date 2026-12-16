from django.db import models

class Genre(models.TextChoices):
    FICTION = 'fiction'
    NON_FICTION = 'non_fiction'
    POETRY = 'poetry'
    DRAMA = 'drama'
    ESSAY = 'essay'
    BIOGRAPHY = 'biography'
    HISTORY = 'history'
    SCIENCE = 'science'
    TECHNOLOGY = 'technology'
    ART = 'art'
    MUSIC = 'music'
    THEATER = 'theater'
    FILM = 'film'
    TV = 'tv'
    OTHER = 'other'

class Author(models.Model):
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Book(models.Model):
    title = models.CharField(max_length=255)
    authors = models.ManyToManyField(Author)
    publication_date = models.DateField()
    isbn = models.CharField(max_length=255, unique=True)
    genre = models.CharField(max_length=255, choices=Genre.choices)
    cover = models.ImageField(blank=True, null=True, upload_to='covers/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return self.title

class Area(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return self.name

class Section(models.Model):
    name = models.CharField(max_length=255)
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.area} - {self.name}"

class Shelf(models.Model):
    name = models.CharField(max_length=255)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.section} - {self.name}"
    class Meta:
        verbose_name = 'Shelf'
        verbose_name_plural = 'Shelves'

class BookCopyStatus(models.TextChoices):
    AVAILABLE = 'available'
    LOANED = 'loaned'
    RESERVED = 'reserved'
    DAMAGED = 'damaged'
    LOST = 'lost'
    OTHER = 'other'

class BookCopy(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    copy_serial_number = models.CharField(max_length=255)
    status = models.CharField(max_length=255, choices=BookCopyStatus.choices)
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Book Copy'
        verbose_name_plural = 'Book Copies'
    def __str__(self):
        return f"{self.book.title} - SN: {self.copy_serial_number}"
