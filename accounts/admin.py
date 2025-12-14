from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'assigned_class', 'total_points', 'is_active']
    list_filter = ['role', 'assigned_class', 'is_active', 'is_staff']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations StudyHub', {
            'fields': ('role', 'assigned_class', 'profile_picture', 'bio', 'phone', 
                      'date_of_birth', 'total_points', 'streak_days')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Informations StudyHub', {
            'fields': ('role', 'assigned_class')
        }),
    )
    
    readonly_fields = ['last_active']
