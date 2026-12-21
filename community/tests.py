from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from .constants import MAX_BIG_AUTO_FIELD_ID, PAGE_SIZE, SKILL_MAX_LENGTH
from .forms import SkillForm
from .models import Project, Skill
from .service import paginate

User = get_user_model()


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class CommunityTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = User.objects.create_user(
            'one@example.org',
            'Password-317',
            name='Иван',
            surname='Котов',
        )
        self.other = User.objects.create_user(
            'two@example.org',
            'Password-318',
            name='Анна',
            surname='Лукина',
        )
        self.item = Project.objects.create(name='Клуб', owner=self.owner)
        self.add = reverse('add_skill', args=[self.owner.pk])
        self.join = reverse('join', args=[self.item.pk])
        self.finish = reverse('complete', args=[self.item.pk])

    def test_guest(self):
        self.assertRedirects(self.client.get('/'), '/project/list/')
        for url in (
            '/users/list/',
            f'/users/{self.owner.pk}/',
            f'/projects/{self.item.pk}/',
        ):
            self.assertEqual(self.client.get(url).status_code, 200)
        for url in (
            self.add,
            self.join,
            self.finish,
            reverse('create'),
            reverse('profile_edit'),
        ):
            self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(self.item.participants.exists())

    def test_registration_login_password_logout(self):
        data = {'email': 'New@example.org', 'password': 'Password-1034'}
        response = self.client.post(
            '/users/register/', dict(data, name='Олег', surname='Ким')
        )
        self.assertRedirects(response, '/users/login/')
        person = User.objects.get(email='new@example.org')
        self.assertTrue(person.avatar.storage.exists(person.avatar.name))
        self.assertRedirects(self.client.post('/users/login/', data), '/project/list/')
        response = self.client.post(
            reverse('password'),
            {
                'old_password': data['password'],
                'new_password1': 'Other-sample-42',
                'new_password2': 'Other-sample-42',
            },
        )
        self.assertRedirects(response, f'/users/{person.pk}/')
        self.assertIn('_auth_user_id', self.client.session)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_skill_lifecycle(self):
        self.client.force_login(self.owner)
        data = self.client.post(self.add, {'name': ' Python '}).json()
        self.assertTrue(data['created'] and data['added'])
        skill = Skill.objects.get(pk=data['skill_id'])
        again = self.client.post(self.add, {'name': 'python'}).json()
        self.assertFalse(again['created'] or again['added'])
        remove = reverse('remove', args=[self.owner.pk, skill.pk])
        self.assertEqual(self.client.post(remove).status_code, 200)
        self.assertEqual(self.client.post(remove).status_code, 404)
        self.assertTrue(Skill.objects.exists())
        data = self.client.post(
            self.add, {'skill_id': skill.pk}, 'application/json'
        ).json()
        self.assertTrue(data['added'])
        self.assertFalse(data['created'])
        self.assertEqual(self.client.post(self.add, {'name': ' '}).status_code, 400)

    def test_suggestions(self):
        for number in reversed(range(12)):
            Skill.objects.create(name='Язык' + str(number).zfill(2))
        Skill.objects.create(name='Другой язык')
        results = self.client.get('/users/skills/', {'q': 'яз'}).json()
        self.assertEqual(len(results), 10)
        self.assertEqual(results[0]['name'], 'Язык00')
        self.assertEqual(results[-1]['name'], 'Язык09')

    def test_filter(self):
        self.owner.skills.add(Skill.objects.create(name='C++'))
        response = self.client.get('/users/list/?skill=C%2B%2B')
        self.assertContains(response, str(self.owner))
        self.assertNotContains(response, str(self.other))
        self.assertContains(response, 'Сбросить')
        self.assertNotContains(self.client.get('/users/list/?skill=C'), str(self.owner))

    def test_access(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.add, {'name': 'SQL'}).status_code, 403)
        self.assertEqual(self.client.post(self.finish).status_code, 403)
        self.assertEqual(
            self.client.get(f'/projects/{self.item.pk}/edit/').status_code, 404
        )
        self.assertNotContains(
            self.client.get(f'/users/{self.owner.pk}/'), 'Добавить навык'
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(self.add, {'name': 'SQL'}).status_code, 403)

    def test_participation(self):
        self.client.force_login(self.other)
        self.assertTrue(self.client.post(self.join).json()['participating'])
        self.assertFalse(self.client.post(self.join).json()['participating'])
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.post(self.finish).json()['project_status'], 'closed'
        )
        self.assertEqual(self.client.post(self.finish).status_code, 409)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.join).status_code, 403)

    def test_project_forms(self):
        self.client.force_login(self.owner)
        data = {
            'name': 'Пример',
            'status': 'open',
            'github_url': 'https://github.com.evil.org',
        }
        self.assertContains(self.client.post(reverse('create'), data), 'Укажите ссылку')
        data['github_url'] = 'https://github.com/example'
        response = self.client.post(reverse('create'), data)
        item = Project.objects.get(name='Пример')
        self.assertRedirects(response, f'/projects/{item.pk}/')
        self.assertIn(self.owner, item.participants.all())
        edit = reverse('edit', args=[item.pk])
        self.assertContains(self.client.get(edit), 'Пример')
        self.client.post(edit, dict(data, name='Обновление'))
        item.refresh_from_db()
        self.assertEqual(item.name, 'Обновление')

    def test_profile_contacts(self):
        self.client.force_login(self.owner)
        url = reverse('profile_edit')
        data = {
            'name': 'Иван',
            'surname': 'Котов',
            'phone': '89991234567',
            'email': self.owner.email,
        }
        self.assertRedirects(self.client.post(url, data), f'/users/{self.owner.pk}/')
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.phone, '+79991234567')
        self.client.force_login(self.other)
        for phone in ('+79991234567', '1234'):
            response = self.client.post(
                url, dict(data, phone=phone, email=self.other.email)
            )
            self.assertIn('phone', response.context['form'].errors)

    def test_demo_and_pagination(self):
        User.objects.all().delete()
        call_command('seed_demo')
        call_command('seed_demo')
        self.assertEqual(User.objects.count(), 13)
        self.assertEqual(Project.objects.count(), 13)
        for url in ('/users/list/', '/project/list/'):
            first = self.client.get(url).context['page']
            second = self.client.get(url + '?page=2').context['page']
            self.assertEqual((len(first), len(second)), (12, 1))
            self.assertGreater(first[0].pk, second[0].pk)

    def test_admin(self):
        admin = User.objects.create_superuser(
            'admin@example.org',
            'Admin-2345',
            name='Иван',
            surname='Ким',
        )
        self.client.force_login(admin)
        for path in (
            'user/add/',
            f'user/{self.owner.pk}/change/',
            'project/',
            'skill/',
        ):
            self.assertEqual(
                self.client.get('/admin/community/' + path).status_code, 200
            )

    def test_project_list_query_count(self):
        self.item.participants.add(self.owner, self.other)
        for size in (1, PAGE_SIZE):
            with self.subTest(size=size), self.assertNumQueries(2):
                response = self.client.get(reverse('projects'))
                self.assertContains(response, 'Участников: 2', count=1)
                self.assertContains(response, 'Участников:', count=size)
            if size == 1:
                Project.objects.bulk_create(
                    [
                        Project(name=f'Команда {i}', owner=self.owner)
                        for i in range(PAGE_SIZE - 1)
                    ]
                )

    def test_project_members_are_prefetched(self):
        self.item.participants.add(self.owner, self.other)
        with self.assertNumQueries(2):
            response = self.client.get(self.item.get_absolute_url())
            self.assertContains(response, 'Участников: 2')
            self.assertNotContains(response, str(self.other))
        self.client.force_login(self.owner)
        with self.assertNumQueries(4):
            response = self.client.get(self.item.get_absolute_url())
            self.assertContains(response, str(self.other))
            self.assertTrue(response.context['joined'])

    def test_profile_counts_and_urls(self):
        self.item.participants.add(self.owner)
        self.assertEqual(self.owner.get_absolute_url(), f'/users/{self.owner.pk}/')
        self.assertEqual(self.item.get_absolute_url(), f'/projects/{self.item.pk}/')
        response = self.client.get(self.owner.get_absolute_url())
        self.assertContains(response, 'Участников: 1')
        self.assertContains(response, self.item.get_absolute_url())

    def test_custom_page_size(self):
        request = RequestFactory().get('/', {'page': 2})
        self.assertEqual(list(paginate(request, range(5), per_page=2)), [2, 3])

    def test_skill_limits(self):
        self.assertTrue(SkillForm({'skill_id': MAX_BIG_AUTO_FIELD_ID}).is_valid())
        self.assertFalse(SkillForm({'skill_id': MAX_BIG_AUTO_FIELD_ID + 1}).is_valid())
        self.assertFalse(SkillForm({'name': 'я' * (SKILL_MAX_LENGTH + 1)}).is_valid())
