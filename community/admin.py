from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .forms import AddUserForm, EditUserForm
from .models import Project, Skill

User = get_user_model()


@admin.register(User)
class AccountAdmin(UserAdmin):
    form = EditUserForm
    add_form = AddUserForm
    list_display = ('email', 'name', 'surname', 'is_staff', 'is_active')
    ordering = ('-date_joined',)
    search_fields = ('email', 'name', 'surname')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (
            'Профиль',
            {
                'fields': (
                    'name',
                    'surname',
                    'avatar',
                    'phone',
                    'github_url',
                    'about',
                    'skills',
                )
            },
        ),
        (
            'Доступ',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                )
            },
        ),
    )
    add_fieldsets = (
        (None, {'fields': ('email', 'name', 'surname', 'password1', 'password2')}),
    )


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'owner__email')
    filter_horizontal = ('participants',)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.participants.add(form.instance.owner)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ('name',)
