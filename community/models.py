from typing import ClassVar

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .constants import (
    ABOUT_MAX_LENGTH,
    NAME_MAX_LENGTH,
    PHONE_MAX_LENGTH,
    PROJECT_NAME_MAX_LENGTH,
    SKILL_KEY_MAX_LENGTH,
    SKILL_MAX_LENGTH,
    STATUS_MAX_LENGTH,
    ProjectStatus,
)
from .managers import ProjectQuerySet, UserManager
from .service import make_avatar
from .validators import normalize_phone, validate_github


class Skill(models.Model):
    name = models.CharField('Навык', max_length=SKILL_MAX_LENGTH, unique=True)
    key = models.CharField(max_length=SKILL_KEY_MAX_LENGTH, unique=True, editable=False)

    class Meta:
        verbose_name = 'навык'
        verbose_name_plural = 'навыки'
        ordering: ClassVar[list[str]] = ['key']

    def clean(self):
        super().clean()
        key = ' '.join(self.name.split()).casefold()
        if Skill.objects.filter(key=key).exclude(pk=self.pk).exists():
            raise ValidationError({'name': 'Такой навык уже есть.'})

    def save(self, *args, **kwargs):
        self.name = ' '.join(self.name.split())
        self.key = self.name.casefold()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField('Имейл', unique=True)
    name = models.CharField('Имя', max_length=NAME_MAX_LENGTH)
    surname = models.CharField('Фамилия', max_length=NAME_MAX_LENGTH)
    avatar = models.ImageField('Аватар', upload_to='avatars/')
    phone = models.CharField(
        'Телефон', max_length=PHONE_MAX_LENGTH, unique=True, null=True, blank=True
    )
    github_url = models.URLField('GitHub', blank=True, validators=[validate_github])
    about = models.TextField('О себе', max_length=ABOUT_MAX_LENGTH, blank=True)
    skills = models.ManyToManyField(Skill, related_name='users', blank=True)
    date_joined = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS: ClassVar[list[str]] = ['name', 'surname']

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = 'пользователи'
        ordering: ClassVar[list[str]] = ['-date_joined', '-pk']

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = normalize_phone(self.phone)
        if not self.avatar:
            self.avatar = make_avatar(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('profile', kwargs={'user_id': self.pk})

    def __str__(self):
        return f'{self.name} {self.surname}'


class Project(models.Model):
    objects = ProjectQuerySet.as_manager()

    name = models.CharField('Название', max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField('Описание', blank=True)
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='owned_projects'
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    github_url = models.URLField('GitHub', blank=True, validators=[validate_github])
    status = models.CharField(
        'Статус',
        max_length=STATUS_MAX_LENGTH,
        default=ProjectStatus.OPEN,
        choices=ProjectStatus.choices,
    )
    participants = models.ManyToManyField(
        User, related_name='participated_projects', blank=True
    )

    class Meta:
        verbose_name = 'проект'
        verbose_name_plural = 'проекты'
        ordering: ClassVar[list[str]] = ['-created_at', '-pk']

    def __str__(self):
        return self.name

    @property
    def is_open(self):
        return self.status == ProjectStatus.OPEN

    def get_absolute_url(self):
        return reverse('project', kwargs={'project_id': self.pk})
