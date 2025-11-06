from django.urls import path
from . import views

urlpatterns = [
 path('login/', views.user_login, name='login'),
    path('reader/dashboard/', views.reader_dashboard, name='reader_dashboard'),
    path('logout/', views.user_logout, name='logout'), 
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
]

