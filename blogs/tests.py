from django.contrib.auth import get_user_model
from django.test import TestCase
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
