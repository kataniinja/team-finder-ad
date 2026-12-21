import json
from http import HTTPStatus

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .constants import SKILL_MAX_LENGTH, SUGGESTION_LIMIT, ProjectStatus
from .forms import LoginForm, ProfileForm, ProjectForm, RegistrationForm, SkillForm
from .models import Project, Skill
from .service import paginate, show_form

User = get_user_model()


def projects(request):
    items = Project.objects.select_related('owner').with_participant_count()
    page = paginate(request, items)
    return render(
        request, 'projects/project_list.html', {'projects': page, 'page': page}
    )


def participants(request):
    active = request.GET.get('skill', '')
    users = User.objects.prefetch_related('skills')
    if active:
        users = users.filter(skills__name=active)
    page = paginate(request, users)
    return render(
        request,
        'users/participants.html',
        {
            'participants': page,
            'page': page,
            'active_skill': active,
            'all_skills': Skill.objects.all(),
        },
    )


def profile(request, user_id):
    person = get_object_or_404(User, pk=user_id)
    owned_projects = person.owned_projects.with_participant_count()
    return render(
        request,
        'users/user-details.html',
        {
            'user': person,
            'owned_projects': owned_projects,
            'skill_max_length': SKILL_MAX_LENGTH,
        },
    )


def project(request, project_id):
    items = Project.objects.select_related('owner').prefetch_related('participants')
    item = get_object_or_404(items, pk=project_id)
    members = item.participants.all()
    joined = request.user.is_authenticated and request.user in members
    return render(
        request,
        'projects/project-details.html',
        {
            'project': item,
            'joined': joined,
            'members': members,
        },
    )


def register(request):
    form = RegistrationForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Профиль создан. Войдите с вашим имейлом и паролем.')
        return redirect('login')
    return show_form(
        request, 'users/register.html', form, 'Регистрация', 'Зарегистрироваться'
    )


def sign_in(request):
    form = LoginForm(request.POST or None)
    if form.is_valid():
        login(request, form.user)
        return redirect('projects')
    return show_form(request, 'users/login.html', form, 'Вход', 'Войти')


@require_POST
def sign_out(request):
    logout(request)
    return redirect('projects')


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST or None, request.FILES or None, instance=request.user
    )
    if form.is_valid():
        form.save()
        return redirect(request.user)
    return show_form(
        request, 'users/edit_profile.html', form, 'Редактировать профиль', 'Сохранить'
    )


@login_required
def password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, 'Пароль изменён.')
        return redirect(request.user)
    return show_form(
        request, 'users/change_password.html', form, 'Сменить пароль', 'Сохранить'
    )


@login_required
@transaction.atomic
def project_form(request, project_id=None):
    item = None
    if project_id is not None:
        item = get_object_or_404(
            Project.objects.select_for_update(), pk=project_id, owner=request.user
        )
    form = ProjectForm(request.POST or None, instance=item)
    if form.is_valid():
        form.instance.owner = request.user
        saved = form.save()
        saved.participants.add(request.user)
        return redirect(saved)
    title = 'Редактировать проект' if item else 'Создать проект'
    action = 'Сохранить изменения' if item else 'Опубликовать'
    return show_form(
        request,
        'projects/create-project.html',
        form,
        title,
        action,
        is_edit=item is not None,
    )


@login_required
@require_POST
@transaction.atomic
def complete(request, project_id):
    item = get_object_or_404(Project.objects.select_for_update(), pk=project_id)
    if item.owner_id != request.user.pk:
        raise PermissionDenied
    if item.status != ProjectStatus.OPEN:
        return JsonResponse({'error': 'Проект уже закрыт.'}, status=HTTPStatus.CONFLICT)
    item.status = ProjectStatus.CLOSED
    item.save(update_fields=['status'])
    return JsonResponse({'status': 'ok', 'project_status': item.status})


@login_required
@require_POST
@transaction.atomic
def participate(request, project_id):
    item = get_object_or_404(Project.objects.select_for_update(), pk=project_id)
    if item.owner_id == request.user.pk or item.status != ProjectStatus.OPEN:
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
    skills = Skill.objects.filter(key__startswith=prefix).values('id', 'name')[
        :SUGGESTION_LIMIT
    ]
    return JsonResponse(list(skills), safe=False)


@login_required
@require_POST
@transaction.atomic
def change_skill(request, user_id, skill_id=None):
    if request.user.pk != user_id:
        raise PermissionDenied
    person = get_object_or_404(User.objects.select_for_update(), pk=user_id)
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
        return JsonResponse(
            {'error': 'Проверьте название навыка.'}, status=HTTPStatus.BAD_REQUEST
        )
    created = False
    if form.cleaned_data['skill_id']:
        skill = get_object_or_404(Skill, pk=form.cleaned_data['skill_id'])
    else:
        name = ' '.join(form.cleaned_data['name'].split())
        skill, created = Skill.objects.get_or_create(
            key=name.casefold(), defaults={'name': name}
        )
    added = not person.skills.filter(pk=skill.pk).exists()
    if added:
        person.skills.add(skill)
    return JsonResponse(
        {'skill_id': skill.pk, 'created': created, 'added': added, 'name': skill.name}
    )
