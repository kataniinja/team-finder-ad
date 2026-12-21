from enum import StrEnum

from django.db.models import TextChoices

NAME_MAX_LENGTH = 124
SKILL_MAX_LENGTH = 124
# Один символ при casefold может развернуться в три.
SKILL_KEY_MAX_LENGTH = SKILL_MAX_LENGTH * 3
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256
PROJECT_NAME_MAX_LENGTH = 200
MAX_BIG_AUTO_FIELD_ID = 2**63 - 1
PAGE_SIZE = 12
SUGGESTION_LIMIT = 10


class ProjectStatus(TextChoices):
    OPEN = 'open', 'Открыт'
    CLOSED = 'closed', 'Закрыт'


STATUS_MAX_LENGTH = max(map(len, ProjectStatus.values))


class AvatarColor(StrEnum):
    BLUE = '#d4e4ff'
    PEACH = '#fde2bf'
    MINT = '#c4f1de'
    PINK = '#f7d9ec'
    LILAC = '#e1dafa'


AVATAR_COLORS = tuple(AvatarColor)
AVATAR_TEXT_COLOR = '#222947'
AVATAR_SIZE = 160
AVATAR_CENTER = (AVATAR_SIZE // 2, AVATAR_SIZE // 2)
AVATAR_FONT_SIZE = AVATAR_SIZE // 2
AVATAR_ANCHOR = 'mm'
