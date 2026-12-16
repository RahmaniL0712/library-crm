from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='crm_home'),
    path('loans/', views.loans, name='crm_loans'),
    path('fines-payments/', views.fines_payments, name='crm_fines'),
]
