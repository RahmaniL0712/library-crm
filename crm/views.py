from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render

from authentication.models import Role
from circulation.models import Loan, Reservation

from .models import Fine, FineStatus, Member, Payment, PaymentStatus


def _dashboard(request, section):
    member = Member.objects.filter(library_user=request.user).first()
    loans = Loan.objects.none()
    reservations = Reservation.objects.none()
    fines = Fine.objects.none()
    payments = Payment.objects.none()

    if member:
        loans = Loan.objects.filter(member=member).select_related(
            'book_copy__book'
        ).order_by('-loan_date', '-pk')
        reservations = Reservation.objects.filter(member=member).select_related(
            'book'
        ).order_by('-reservation_date', '-pk')
        fines = Fine.objects.filter(member=member).order_by('-created_at', '-pk')
        payments = Payment.objects.filter(member=member).order_by(
            '-payment_date', '-pk'
        )

    pending_fines = fines.filter(status=FineStatus.PENDING).aggregate(
        total=Sum('amount')
    )['total'] or 0
    pending_payments = payments.filter(status=PaymentStatus.PENDING).aggregate(
        total=Sum('amount')
    )['total'] or 0

    return render(request, 'crm/home.html', {
        'member': member,
        'section': section,
        'loans': loans,
        'reservations': reservations,
        'fines': fines,
        'payments': payments,
        'active_loan_count': loans.filter(return_date__isnull=True).count(),
        'pending_fine_total': pending_fines,
        'pending_payment_total': pending_payments,
        'is_location_manager': request.user.role in (
            Role.ADMIN,
            Role.LIBRARIAN,
            Role.STAFF,
        ),
    })


@login_required
def home(request):
    return _dashboard(request, 'profile')


@login_required
def loans(request):
    return _dashboard(request, 'loans')


@login_required
def fines_payments(request):
    return _dashboard(request, 'fines')
