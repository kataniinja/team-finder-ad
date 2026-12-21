from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.shortcuts import render
from PIL import Image, ImageDraw, ImageFont

from .constants import (
    AVATAR_ANCHOR,
    AVATAR_CENTER,
    AVATAR_COLORS,
    AVATAR_FONT_SIZE,
    AVATAR_SIZE,
    AVATAR_TEXT_COLOR,
    PAGE_SIZE,
)


def make_avatar(name):
    letter = name[:1].upper()[:1]
    color = AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]
    image = Image.new('RGB', (AVATAR_SIZE, AVATAR_SIZE), color)
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', AVATAR_FONT_SIZE)
    except OSError:
        font = ImageFont.truetype('arial.ttf', AVATAR_FONT_SIZE)
    ImageDraw.Draw(image).text(
        AVATAR_CENTER, letter, AVATAR_TEXT_COLOR, font=font, anchor=AVATAR_ANCHOR
    )
    data = BytesIO()
    image.save(data, 'PNG')
    return ContentFile(data.getvalue(), name=f'{uuid4().hex}.png')


def paginate(request, items, per_page=PAGE_SIZE):
    return Paginator(items, per_page).get_page(request.GET.get('page'))


def show_form(request, template, form, title, action, **context):
    return render(
        request, template, dict(form=form, title=title, action=action, **context)
    )
