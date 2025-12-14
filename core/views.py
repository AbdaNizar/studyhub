from django.shortcuts import render, redirect

def home(request):
    """Page d'accueil"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'core/home.html')
