import json

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import LoginForm, ProfileForm, ProjectForm, RegistrationForm, SkillForm
from .models import Project, Skill, User


def paginate(request, items):
    return Paginator(items, 12).get_page(request.GET.get('page'))


def projects(request):
    page = paginate(request, Project.objects.select_related('owner'))
    return render(request, 'projects/project_list.html', {'projects': page, 'page': page})


def participants(request):
    active = request.GET.get('skill', '')
    users = User.objects.prefetch_related('skills')
    if active:
        users = users.filter(skills__name=active)
    page = paginate(request, users)
    return render(request, 'users/participants.html', {
        'participants': page, 'page': page, 'active_skill': active,
        'all_skills': Skill.objects.all(),
    })


def profile(request, pk):
    person = get_object_or_404(User, pk=pk)
    return render(request, 'users/user-details.html', {'user': person})


def project(request, pk):
    item = get_object_or_404(Project.objects.select_related('owner'), pk=pk)
    joined = request.user.is_authenticated and item.participants.filter(pk=request.user.pk).exists()
    return render(request, 'projects/project-details.html', {'project': item, 'joined': joined})


def show_form(request, template, form, title, action, **context):
    return render(request, template, dict(form=form, title=title, action=action, **context))


def register(request):
    form = RegistrationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Профиль создан. Войдите с вашим имейлом и паролем.')
        return redirect('login')
    return show_form(request, 'users/register.html', form, 'Регистрация', 'Зарегистрироваться')


def sign_in(request):
    form = LoginForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.user)
        return redirect('projects')
    return show_form(request, 'users/login.html', form, 'Вход', 'Войти')


@require_POST
def sign_out(request):
    logout(request)
    return redirect('projects')


@login_required
def edit_profile(request):
    form = ProfileForm(instance=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile', pk=request.user.pk)
    return show_form(request, 'users/edit_profile.html', form, 'Редактировать профиль', 'Сохранить')


@login_required
def password(request):
    form = PasswordChangeForm(request.user, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, 'Пароль изменён.')
        return redirect('profile', pk=request.user.pk)
    return show_form(request, 'users/change_password.html', form, 'Сменить пароль', 'Сохранить')


@login_required
@transaction.atomic
def project_form(request, pk=None):
    item = None
    if pk is not None:
        item = get_object_or_404(Project.objects.select_for_update(), pk=pk, owner=request.user)
    form = ProjectForm(request.POST if request.method == 'POST' else None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.instance.owner = request.user
        saved = form.save()
        saved.participants.add(request.user)
        return redirect('project', pk=saved.pk)
    title = 'Редактировать проект' if item else 'Создать проект'
    action = 'Сохранить изменения' if item else 'Опубликовать'
    return show_form(request, 'projects/create-project.html', form, title, action,
                     is_edit=item is not None)


@login_required
@require_POST
@transaction.atomic
def complete(request, pk):
    item = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if item.owner_id != request.user.pk:
        raise PermissionDenied
    if item.status != 'open':
        return JsonResponse({'error': 'Проект уже закрыт.'}, status=409)
    item.status = 'closed'
    item.save(update_fields=['status'])
    return JsonResponse({'status': 'ok', 'project_status': item.status})


@login_required
@require_POST
@transaction.atomic
def participate(request, pk):
    item = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if item.owner_id == request.user.pk or item.status != 'open':
        raise PermissionDenied
    joined = item.participants.filter(pk=request.user.pk).exists()
    if joined:
        item.participants.remove(request.user)
    else:
        item.participants.add(request.user)
    return JsonResponse({'status': 'ok', 'participating': not joined})


@require_GET
def suggestions(request):
    prefix = request.GET.get('q', '').strip().casefold()
    skills = Skill.objects.filter(key__startswith=prefix).values('id', 'name')[:10]
    return JsonResponse(list(skills), safe=False)


@login_required
@require_POST
@transaction.atomic
def change_skill(request, pk, skill_id=None):
    if request.user.pk != pk:
        raise PermissionDenied
    person = get_object_or_404(User.objects.select_for_update(), pk=pk)
    if skill_id is not None:
        skill = get_object_or_404(person.skills, pk=skill_id)
        person.skills.remove(skill)
        return JsonResponse({'status': 'ok'})
    data = request.POST
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except (ValueError, UnicodeError):
            data = None
    form = SkillForm(data if isinstance(data, dict) else {})
    if not form.is_valid():
        return JsonResponse({'error': 'Проверьте название навыка.'}, status=400)
    created = False
    if form.cleaned_data['skill_id']:
        skill = get_object_or_404(Skill, pk=form.cleaned_data['skill_id'])
    else:
        name = ' '.join(form.cleaned_data['name'].split())
        skill, created = Skill.objects.get_or_create(key=name.casefold(), defaults={'name': name})
    added = not person.skills.filter(pk=skill.pk).exists()
    if added:
        person.skills.add(skill)
    return JsonResponse({'skill_id': skill.pk, 'created': created, 'added': added,
                         'name': skill.name})
