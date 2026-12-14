from unittest.mock import patch

import requests
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import BlogPost, Project


class BlogAccessTests(TestCase):
    """作业第 4 页的四条访问规则，各写一条用例。"""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.mina = User.objects.create_user('mina', password='pw-mina-2026')
        cls.kai = User.objects.create_user('kai', password='pw-kai-2026')
        cls.post = BlogPost.objects.create(
            title='周末的整理',
            text='第一段正文。\n\n第二段正文。',
            owner=cls.mina,
        )
        cls.other = BlogPost.objects.create(
            title='另一篇文章',
            text='用来检查排序。',
            owner=cls.mina,
        )
        Project.objects.create(title='示例项目', subtitle='一句话简介', status=Project.STATUS_DONE)

    def test_guest_reads_homepage_and_posts(self):
        home = self.client.get(reverse('blogs:home'))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, self.post.title)
        self.assertContains(home, self.other.title)

        detail = self.client.get(self.post.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, '第二段正文。')

    def test_homepage_lists_posts_newest_first(self):
        posts = self.client.get(reverse('blogs:home')).context['posts']
        self.assertEqual([post.pk for post in posts], [self.other.pk, self.post.pk])

    def test_guest_is_asked_to_sign_in_before_writing(self):
        new_url = reverse('blogs:post_new')
        self.assertRedirects(self.client.get(new_url), '%s?next=%s' % (reverse('login'), new_url))

        edit_url = reverse('blogs:post_edit', args=[self.post.pk])
        self.assertRedirects(self.client.get(edit_url), '%s?next=%s' % (reverse('login'), edit_url))

    def test_guest_cannot_post_new_article(self):
        response = self.client.post(reverse('blogs:post_new'), {'title': '游客', 'text': '不该成功'})
        self.assertEqual(BlogPost.objects.filter(title='游客').count(), 0)
        self.assertEqual(response.status_code, 302)

    def test_new_post_is_owned_by_signed_in_user(self):
        self.client.force_login(self.kai)
        response = self.client.post(
            reverse('blogs:post_new'),
            {'title': 'Kai 的第一篇', 'text': '作者应该是 Kai。'},
        )
        created = BlogPost.objects.get(title='Kai 的第一篇')
        self.assertEqual(created.owner, self.kai)
        self.assertRedirects(response, created.get_absolute_url())

    def test_author_edits_own_post(self):
        self.client.force_login(self.mina)
        response = self.client.post(
            reverse('blogs:post_edit', args=[self.post.pk]),
            {'title': '周末的整理（改过标题）', 'text': self.post.text},
        )
        self.assertRedirects(response, self.post.get_absolute_url())
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '周末的整理（改过标题）')
        self.assertEqual(BlogPost.objects.filter(pk=self.post.pk).count(), 1)

    def test_other_user_cannot_edit_someone_elses_post(self):
        self.client.force_login(self.kai)
        edit_url = reverse('blogs:post_edit', args=[self.post.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 403)

        response = self.client.post(edit_url, {'title': '被别人改了', 'text': '不应该写进去'})
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '周末的整理')


class BackgroundApiTests(TestCase):
    """Lolicon 图源的服务端代理：图池缓存、轮换不重复、尺寸回退与限流处理。"""

    def setUp(self):
        cache.clear()

    @staticmethod
    def _item(pid, width, height):
        return {'pid': pid, 'width': width, 'height': height, 'urls': {
            'original': 'https://i.pixiv.re/%s.jpg' % pid,
            'regular': 'https://i.pixiv.re/%s_r.jpg' % pid,
        }}

    @override_settings(BACKGROUND_TAGS=[])
    @patch('blogs.views.lolicon_api.fetch')
    def test_returns_1080p_candidate_and_passes_expected_params(self, fetch):
        fetch.return_value = {'data': [self._item(1, 1920, 1080)]}
        response = self.client.get(reverse('blogs:random_bg'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'ok': True, 'url': 'https://i.pixiv.re/1.jpg', 'width': 1920, 'height': 1080})
        fetch.assert_called_once_with(num=20, r18=0, size=['regular', 'original'], excludeAI='true', aspectRatio='gte1.777lte1.778')

    @override_settings(BACKGROUND_TAGS=['風景', 'blue_sky|sky'])
    @patch('blogs.views.lolicon_api.fetch')
    def test_tags_from_settings_are_passed_through(self, fetch):
        fetch.return_value = {'data': [self._item(2, 1920, 1080)]}
        self.assertEqual(self.client.get(reverse('blogs:random_bg')).status_code, 200)
        fetch.assert_called_once_with(tags=['風景', 'blue_sky|sky'], num=20, r18=0, size=['regular', 'original'], excludeAI='true', aspectRatio='gte1.777lte1.778')

    @patch('blogs.views.lolicon_api.fetch')
    def test_pool_is_cached_so_upstream_is_asked_once(self, fetch):
        fetch.return_value = {'data': [self._item(3, 1920, 1080), self._item(4, 2048, 1152)]}
        for _ in range(3):
            self.client.get(reverse('blogs:random_bg'))
        self.assertEqual(fetch.call_count, 1)

    @patch('blogs.views.lolicon_api.fetch')
    def test_rotates_through_pool_without_repeating(self, fetch):
        fetch.return_value = {'data': [self._item(11, 1920, 1080), self._item(12, 1920, 1080), self._item(13, 1920, 1080)]}
        seen = [self.client.get(reverse('blogs:random_bg')).json()['url'] for _ in range(3)]
        self.assertEqual(sorted(seen), ['https://i.pixiv.re/11.jpg', 'https://i.pixiv.re/12.jpg', 'https://i.pixiv.re/13.jpg'])

    @patch('blogs.views.lolicon_api.fetch')
    def test_oversized_original_falls_back_to_regular_1200(self, fetch):
        fetch.return_value = {'data': [self._item(21, 4000, 2250)]}
        payload = self.client.get(reverse('blogs:random_bg')).json()
        self.assertEqual(payload['url'], 'https://i.pixiv.re/21_r.jpg')
        self.assertEqual((payload['width'], payload['height']), (1200, 675))

    @patch('blogs.views.lolicon_api.fetch')
    def test_rate_limit_gives_429(self, fetch):
        refused = requests.HTTPError('429 Too Many Requests')
        refused.response = requests.Response()
        refused.response.status_code = 429
        fetch.side_effect = refused
        response = self.client.get(reverse('blogs:random_bg'))
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()['error'], 'rate_limited')

    @patch('blogs.views.lolicon_api.fetch', side_effect=RuntimeError('boom'))
    def test_upstream_error_gives_502(self, fetch):
        response = self.client.get(reverse('blogs:random_bg'))
        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.json()['ok'])

    @patch('blogs.views.lolicon_api.fetch', return_value={'error': '', 'data': []})
    def test_empty_result_gives_502(self, fetch):
        self.assertEqual(self.client.get(reverse('blogs:random_bg')).status_code, 502)

class AccountFlowTests(TestCase):
    """注册与个人设置：注册即登录，设置页只有本人能进。"""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.mina = User.objects.create_user('mina', password='pw-mina-2026')
        cls.kai = User.objects.create_user('kai', password='pw-kai-2026')
        BlogPost.objects.create(title='我的第一篇', text='正文。', owner=cls.mina)
        BlogPost.objects.create(title='别人的文章', text='正文。', owner=cls.kai)

    def test_guest_can_open_register_page(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '注册并登录')

    def test_register_creates_account_and_signs_in(self):
        response = self.client.post(reverse('register'), {
            'username': 'newcomer',
            'password1': 'blogpass-2026',
            'password2': 'blogpass-2026',
        })
        self.assertRedirects(response, reverse('blogs:home'))
        created = get_user_model().objects.get(username='newcomer')
        self.assertEqual(int(self.client.session['_auth_user_id']), created.pk)

    def test_register_rejects_duplicate_username(self):
        response = self.client.post(reverse('register'), {
            'username': 'mina',
            'password1': 'blogpass-2026',
            'password2': 'blogpass-2026',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_user_model().objects.filter(username='mina').count(), 1)

    def test_new_account_still_cannot_edit_others_post(self):
        User = get_user_model()
        newcomer = User.objects.create_user('newcomer2', password='pw-newcomer-2026')
        self.client.force_login(newcomer)
        post = BlogPost.objects.get(title='我的第一篇')
        self.assertEqual(self.client.get(reverse('blogs:post_edit', args=[post.pk])).status_code, 403)

    def test_settings_requires_sign_in(self):
        settings_url = reverse('settings')
        self.assertRedirects(
            self.client.get(settings_url),
            '%s?next=%s' % (reverse('login'), settings_url),
        )

    def test_settings_lists_only_my_posts(self):
        self.client.force_login(self.mina)
        response = self.client.get(reverse('settings'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '我的第一篇')
        self.assertNotContains(response, '别人的文章')
        self.assertContains(response, 'data-theme-set="warm"')


class ProjectShowcaseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for index in range(4):
            Project.objects.create(
                title='项目 %d' % index,
                subtitle='简介 %d' % index,
                is_featured=index < 3,
                sort_order=index,
            )

    def test_homepage_shows_at_most_three_featured_projects(self):
        context = self.client.get(reverse('blogs:home')).context
        self.assertEqual(len(context['featured_projects']), 3)
        self.assertEqual(context['project_total'], 4)

    def test_projects_page_lists_all_projects(self):
        response = self.client.get(reverse('blogs:projects'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '项目 3')
        self.assertEqual(len(response.context['projects']), 4)
