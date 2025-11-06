from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Basin
from .models import BasinSite
from .models import Parameter
from .models import ReadingSchedule
from .models import Reading
from .models import User,ExportLog

# Register your models here.
admin.site.register(Basin)
admin.site.register(BasinSite)
admin.site.register(Parameter)
admin.site.register(ReadingSchedule)
admin.site.register(Reading)
admin.site.register(ExportLog)

# Register custom User model
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone_number')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Roles', {'fields': ('role',)}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)

