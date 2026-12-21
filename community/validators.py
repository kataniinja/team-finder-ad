import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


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
