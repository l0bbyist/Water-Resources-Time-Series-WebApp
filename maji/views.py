from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .models import User, BasinSite, Parameter, Reading
from django.contrib.auth.decorators import login_required

# Create your views here.

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_active:
            login(request, user)

            # Redirect based on role
            if user.role == User.Role.READER:
                return redirect('reader_dashboard')
            elif user.role in [User.Role.BASIN_ADMIN, User.Role.SUPER_USER]:
                return redirect('admin_dashboard')
            else:
                logout(request)
                messages.error(request, "User role not recognized.")
                return redirect('login')

        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'login.html')



@login_required
def reader_dashboard(request):
    if request.user.role != User.Role.READER:
        return redirect('login')

    assigned_sites = request.user.assigned_sites.filter(is_active=True)
    parameters = Parameter.objects.filter(is_active=True)
    recent_readings = Reading.objects.filter(reader=request.user).order_by('-scheduled_datetime')[:10]

    context = {
        'assigned_sites': assigned_sites,
        'parameters': parameters,
        'recent_readings': recent_readings,
    }

    return render(request, 'eric.html', context)
    

@login_required
def admin_dashboard(request):
    # Only allow BASIN_ADMIN or SUPER_USER
    if request.user.role not in [User.Role.BASIN_ADMIN, User.Role.SUPER_USER]:
        return redirect('login')

    # Example context (you can add real data later)
    context = {
        'user': request.user,
        # Add more data for admin dashboard like basins, readings, exports
    }

    return render(request, 'index.html', context)


# redirect to login page after logout
def user_logout(request):
    logout(request)
    return redirect('login')  


