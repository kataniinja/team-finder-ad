import re
from io import BytesIO
from urllib.parse import urlsplit
from uuid import uuid4

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont


def validate_github(value):
    url = urlsplit(value)
    hosts = ('github.com', 'www.github.com')
    if url.scheme not in ('http', 'https') or url.netloc.lower() not in hosts:
        raise ValidationError('Укажите ссылку на github.com.')


def normalize_phone(value):
    if not value:
        return None
    if not re.fullmatch(r'(?:8|\+7)[0-9]{10}', value):
        raise ValidationError('Используйте формат 8XXXXXXXXXX или +7XXXXXXXXXX.')
    return '+7' + value[-10:]


def make_avatar(name):
    letter = name[:1].upper()
    colors = ['#d4e4ff', '#fde2bf', '#c4f1de', '#f7d9ec', '#e1dafa']
    image = Image.new('RGB', (160, 160), colors[sum(map(ord, name)) % len(colors)])
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', 80)
    except OSError:
        font = ImageFont.truetype('arial.ttf', 80)
    ImageDraw.Draw(image).text((80, 76), letter, '#222947', font=font, anchor='mm')
    data = BytesIO()
    image.save(data, 'PNG')
    return ContentFile(data.getvalue(), name=f'{uuid4().hex}.png')


class Skill(models.Model):
    name = models.CharField('Навык', max_length=124, unique=True)
    key = models.CharField(max_length=372, unique=True, editable=False)

    class Meta:
        ordering = ['key']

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


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **fields):
        return self.create_user(email, password, is_staff=True, is_superuser=True, **fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField('Имейл', unique=True)
    name = models.CharField('Имя', max_length=124)
    surname = models.CharField('Фамилия', max_length=124)
    avatar = models.ImageField('Аватар', upload_to='avatars/')
    phone = models.CharField('Телефон', max_length=12, unique=True, null=True, blank=True)
    github_url = models.URLField('GitHub', blank=True, validators=[validate_github])
    about = models.TextField('О себе', max_length=256, blank=True)
    skills = models.ManyToManyField(Skill, related_name='users', blank=True)
    date_joined = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'surname']

    class Meta:
        ordering = ['-date_joined', '-pk']

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = normalize_phone(self.phone)
        if not self.avatar:
            self.avatar = make_avatar(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} {self.surname}'


class Project(models.Model):
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_projects')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    github_url = models.URLField('GitHub', blank=True, validators=[validate_github])
    status = models.CharField('Статус', max_length=6, default='open',
                              choices=[('open', 'Открыт'), ('closed', 'Закрыт')])
    participants = models.ManyToManyField(User, related_name='participated_projects', blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return self.name
