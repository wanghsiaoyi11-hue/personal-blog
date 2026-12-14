from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """一篇文章：标题、正文、发布时间和被谁写的。"""

    title = models.CharField('标题', max_length=200)
    text = models.TextField('正文')
    date_added = models.DateTimeField('发布时间', auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='作者',
        related_name='blog_posts',
    )

    class Meta:
        ordering = ['-date_added', '-id']
        verbose_name = '文章'
        verbose_name_plural = '文章'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('blogs:post_detail', args=[self.pk])

    @property
    def excerpt(self):
        """首页列表上的一句话摘要。"""
        flat = ' '.join(self.text.split())
        return flat[:96] + '…' if len(flat) > 96 else flat


class Project(models.Model):
    """项目展示位的一条记录，在后台随时增删，首页与 /projects/ 会同步。"""

    ACCENT_SAND = "sand"
    ACCENT_CLAY = "clay"
    ACCENT_SAGE = "sage"
    ACCENT_MIST = "mist"
    ACCENT_AMBER = "amber"

    ACCENT_CHOICES = [
        (ACCENT_SAND, '暖沙'),
        (ACCENT_CLAY, '陶土'),
        (ACCENT_SAGE, '鼠尾草'),
        (ACCENT_MIST, '雾蓝'),
        (ACCENT_AMBER, '琥珀'),
    ]

    STATUS_BUILDING = "building"
    STATUS_DONE = "done"
    STATUS_PLANNED = "planned"

    STATUS_CHOICES = [
        (STATUS_DONE, '已完成'),
        (STATUS_BUILDING, '开发中'),
        (STATUS_PLANNED, '筹备中'),
    ]

    title = models.CharField('项目名', max_length=120)
    subtitle = models.CharField('一句话简介', max_length=200)
    description = models.TextField('详细说明', blank=True)
    tech = models.CharField('技术栈', max_length=200, blank=True, help_text='用顿号或逗号分隔，例如：Django、SQLite、HTML/CSS')
    accent = models.CharField('卡片配色', max_length=10, choices=ACCENT_CHOICES, default=ACCENT_SAND)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default=STATUS_BUILDING)
    repo_url = models.URLField('仓库地址', blank=True)
    live_url = models.URLField('在线地址', blank=True)
    is_featured = models.BooleanField('在首页展示', default=True)
    sort_order = models.IntegerField('排序（小的在前）', default=0)
    date_added = models.DateTimeField('加入时间', auto_now_add=True)

    class Meta:
        ordering = ['sort_order', '-date_added']
        verbose_name = '项目'
        verbose_name_plural = '项目'

    def __str__(self):
        return self.title

    @property
    def tech_list(self):
        """把技术栈字符串拆成模板里可循环的标签。"""
        raw = self.tech.replace('，', ',').replace('、', ',')
        return [item.strip() for item in raw.split(',') if item.strip()]

    @property
    def initial(self):
        return self.title[:1].upper()
