from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='catalog_home'),
    path('<int:book_id>/circulate/', views.circulate, name='catalog_circulate'),
    path('locations/', views.locations, name='catalog_locations'),
]
