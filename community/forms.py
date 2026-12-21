from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import Project, User, normalize_phone


class EmailForm(forms.ModelForm):
    def clean_email(self):
        return self.cleaned_data['email'].lower()


class RegistrationForm(EmailForm):
    password = forms.CharField(label='Пароль', strip=False, widget=forms.PasswordInput,
                               validators=[validate_password], help_text='Минимум 8 символов.')

    class Meta:
        model = User
        fields = ('name', 'surname', 'email', 'password')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label='Имейл')
    password = forms.CharField(label='Пароль', strip=False, widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        if 'email' in data and 'password' in data:
            self.user = authenticate(email=data['email'].lower(), password=data['password'])
            if self.user is None:
                raise forms.ValidationError('Неверный имейл или пароль')
        return data


class ProfileForm(EmailForm):
    class Meta:
        model = User
        fields = ('name', 'surname', 'email', 'avatar', 'about', 'phone', 'github_url')
        help_texts = {'phone': '8XXXXXXXXXX или +7XXXXXXXXXX'}

    def clean_phone(self):
        return normalize_phone(self.cleaned_data['phone'])


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('name', 'description', 'github_url', 'status')


class SkillForm(forms.Form):
    skill_id = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)
    name = forms.CharField(required=False, max_length=124)

    def clean(self):
        data = super().clean()
        if bool(data.get('skill_id')) == bool(data.get('name')):
            raise forms.ValidationError('Выберите навык или введите название.')
        return data
