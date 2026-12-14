import logging
import random

import lolicon_api
from django.conf import settings
from django.core.cache import cache
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_GET
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import BlogPostForm, SignUpForm
from .models import BlogPost, Project

logger = logging.getLogger(__name__)


class HomeView(ListView):
    """首页：作者介绍 + 按时间倒序的全部文章 + 项目展示条。"""

    model = BlogPost
    template_name = 'blogs/home.html'
    context_object_name = 'posts'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['featured_projects'] = Project.objects.filter(is_featured=True)[:3]
        context['project_total'] = Project.objects.count()
        return context


class PostDetailView(DetailView):
    """文章全文，游客也能读。"""

    model = BlogPost
    template_name = 'blogs/post_detail.html'
    context_object_name = 'post'


class PostCreateView(LoginRequiredMixin, CreateView):
    """新建文章：保存时把作者设成当前登录用户。"""

    model = BlogPost
    form_class = BlogPostForm
    template_name = 'blogs/post_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_mode'] = 'create'
        context['form_heading'] = '写一篇新文章'
        context['form_hint'] = '保存后作者会自动记为当前登录账号。'
        return context

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, '文章已发布。')
        return super().form_valid(form)


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """编辑文章：只有作者本人可以进表单，其他人直接拿到 403。"""

    model = BlogPost
    form_class = BlogPostForm
    template_name = 'blogs/post_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_mode'] = 'edit'
        context['form_heading'] = '编辑这篇文章'
        context['form_hint'] = '仅作者本人可以修改，保存后立刻生效。'
        return context

    def test_func(self):
        """在表单被处理之前，先比对登录用户和文章 owner。"""
        post = self.get_object()
        return post.owner_id == self.request.user.id

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return render(
                self.request,
                'blogs/post_forbidden.html',
                {'post': self.get_object()},
                status=403,
            )
        return super().handle_no_permission()

    def form_valid(self, form):
        messages.success(self.request, '修改已保存。')
        return super().form_valid(form)


class RegisterView(CreateView):
    """注册：建完账号直接登录，不用再输一遍。"""

    form_class = SignUpForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('blogs:home')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('blogs:home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, '注册成功，已经用新账号登录。')
        return response


class SettingsView(LoginRequiredMixin, TemplateView):
    """个人设置：账号信息、页面色调、我写过的文章。"""

    template_name = 'blogs/settings.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['my_posts'] = self.request.user.blog_posts.all()[:10]
        return context


# 背景图统一要 16:9（约 1920x1080）：先用 aspectRatio 筛掉其他比例，再从候选里挑。
BACKGROUND_SIZE = (1920, 1080)
BACKGROUND_ASPECT = 'gte1.777lte1.778'   # 16:9，比值四舍五入到三位小数，写法见 Lolicon 文档 aspectRatio
BACKGROUND_POOL_SECONDS = 15 * 60        # 一池候选缓存多久
BACKGROUND_RECENT_KEEP = 8               # 记住最近发过的几张，尽量不连着重复
BACKGROUND_MAX_ORIGINAL_WIDTH = 2600     # 原图宽于此的改发 master1200，省流量也省等待


def _distance_to_1080p(item):
    width = item.get('width') or 0
    height = item.get('height') or 0
    return abs(width - BACKGROUND_SIZE[0]) + abs(height - BACKGROUND_SIZE[1])


def _background_keys(tags):
    suffix = '|'.join(tags) if tags else 'all'
    return 'bg-pool:%s' % suffix, 'bg-recent:%s' % suffix


def _normalise_pool(items):
    """把接口给的候选整理成 {pid, width, height, url}；宽过头的改发 regular（master1200），回来仍是 16:9。"""
    pool = []
    for item in items:
        urls = item.get('urls') or {}
        width, height = item.get('width') or 0, item.get('height') or 0
        if not width or not height or not item.get('pid'):
            continue
        if width <= BACKGROUND_MAX_ORIGINAL_WIDTH and urls.get('original'):
            url = urls['original']
        elif urls.get('regular'):
            url = urls['regular']
            width, height = 1200, round(1200 * height / width)
        else:
            continue
        pool.append({'pid': item['pid'], 'width': width, 'height': height, 'url': url})
    return pool


@require_GET
def random_background(request):
    """随机背景的 Lolicon 图源：服务端代取（浏览器直连带 Origin 的请求会被它 403）。

    Lolicon 限流很紧（实测连发两次就开始 429），所以一次 num=20 的候选放进缓存当「图池」，
    之后每位访客从池子里换着取；并记住最近发过的 pid，尽量不连着重复。
    """
    tags = [tag for tag in getattr(settings, 'BACKGROUND_TAGS', []) if tag]
    pool_key, recent_key = _background_keys(tags)
    pool = cache.get(pool_key)

    if not pool:
        params = {
            'num': 20,
            'r18': 0,
            'size': ['regular', 'original'],
            'excludeAI': 'true',
            'aspectRatio': BACKGROUND_ASPECT,
        }
        if tags:
            params['tags'] = tags
        try:
            payload = lolicon_api.fetch(**params) or {}
        except Exception as exc:
            status = getattr(getattr(exc, 'response', None), 'status_code', None)
            logger.warning('Lolicon API 取图失败（HTTP %s）', status, exc_info=True)
            if status == 429:
                return JsonResponse({'ok': False, 'error': 'rate_limited'}, status=429)
            return JsonResponse({'ok': False, 'error': 'lolicon unavailable'}, status=502)
        pool = _normalise_pool(payload.get('data') or [])
        if not pool:
            return JsonResponse({'ok': False, 'error': 'lolicon unavailable'}, status=502)
        cache.set(pool_key, pool, BACKGROUND_POOL_SECONDS)

    recent = cache.get(recent_key) or []
    fresh = [item for item in pool if item['pid'] not in recent] or pool
    fresh.sort(key=_distance_to_1080p)
    pick = random.choice(fresh[:5])   # 在离 1920x1080 最近的前五张里随机挑，不再每次都同一张
    cache.set(recent_key, (recent + [pick['pid']])[-BACKGROUND_RECENT_KEEP:], BACKGROUND_POOL_SECONDS)

    return JsonResponse({'ok': True, 'url': pick['url'], 'width': pick['width'], 'height': pick['height']})


class ProjectListView(ListView):
    """全部项目；首页只放前三个。"""
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['done_count'] = Project.objects.filter(status=Project.STATUS_DONE).count()
        return context
