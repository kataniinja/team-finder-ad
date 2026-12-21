from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from community.constants import ProjectStatus
from community.models import Project, Skill

User = get_user_model()

EXAMPLES = [
    (
        'Алина Соколова',
        'Python Django',
        'Книжный клуб',
        'Выбираем книгу месяца и согласуем время встречи. Ищу разработчика для бота с напоминаниями.',
    ),
    (
        'Роман Ким',
        'Java Kotlin',
        'Пульс района',
        'Собираем на одной карте спортивные площадки и расписания бесплатных тренировок.',
    ),
    (
        'Лев Крылов',
        'Python SQL',
        'Бюджет поездки',
        'Делим расходы между друзьями с учётом валют. Нужна помощь с импортом чеков.',
    ),
    (
        'Анна Юдина',
        'Figma CSS',
        'Мастерская афиш',
        'Готовим набор адаптивных шаблонов для студенческих мероприятий.',
    ),
    (
        'Егор Серов',
        'Go Docker',
        'Тихий час',
        'Сервис бронирования свободных аудиторий для тихой работы в университете.',
    ),
    (
        'Елена Миронова',
        'Python FastAPI',
        'Лапа рядом',
        'Помогаем волонтёрам приюта распределять прогулки с собаками по сменам.',
    ),
    (
        'Илья Лебедев',
        'React TypeScript',
        'Город в кадре',
        'Сравниваем старые фотографии улиц с современными снимками на интерактивной карте.',
    ),
    (
        'Дарья Белова',
        'Figma UX',
        'Курс на практику',
        'Каталог стажировок для начинающих специалистов. Ищем помощь с поиском и фильтрами.',
    ),
    (
        'Олег Волков',
        'Docker PostgreSQL',
        'Дежурный бот',
        'Автоматизируем расписание дежурств и обмен сменами в Telegram.',
    ),
    (
        'Вера Орлова',
        'Python Pandas',
        'Чистый воздух',
        'Строим графики по открытым данным городских метеостанций. Нужна проверка качества данных.',
    ),
    (
        'Павел Смирнов',
        'JavaScript Vue',
        'Обмен вещами',
        'Делаем доску объявлений для общежитий. На очереди фотографии и поиск по категориям.',
    ),
    (
        'Софья Лукина',
        'Figma HTML',
        'Сад на балконе',
        'Создаём календарь ухода за растениями с учётом климата и освещённости.',
    ),
    (
        'Марк Петров',
        'Python Django',
        'Веломаршруты',
        'Собираем маршруты выходного дня. Ищу напарника для работы с картами и загрузкой треков.',
    ),
]


class Command(BaseCommand):
    help = 'Добавляет демонстрационные профили с проектами при первом запуске.'

    @transaction.atomic
    def handle(self, *args, **options):
        if User.objects.exists():
            return
        for index, (person, skills, title, description) in enumerate(EXAMPLES, 1):
            name, surname = person.split()
            user = User.objects.create_user(
                email=f'demo{index}@example.com',
                password='TeamDemo-2026',
                name=name,
                surname=surname,
                about=f'Развиваю проект «{title}».',
                phone='+7000000' + str(index).zfill(4),
            )
            for word in skills.split():
                skill, _ = Skill.objects.get_or_create(name=word)
                user.skills.add(skill)
            project = Project.objects.create(
                owner=user,
                name=title,
                description=description,
                status=ProjectStatus.CLOSED if index in (2, 8) else ProjectStatus.OPEN,
            )
            project.participants.add(user)
        self.stdout.write('Создано 13 демопрофилей с проектами.')
