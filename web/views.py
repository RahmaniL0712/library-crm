from django.shortcuts import redirect
from django.shortcuts import render


def home(request):
    if request.user.is_authenticated:
        return redirect('crm_home')
    return render(request, 'home.html')


def about(request):
    return render(request, 'about.html')


def contact(request):
    return render(request, 'contact.html')
