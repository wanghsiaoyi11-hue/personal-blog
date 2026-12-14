import logging

import lolicon_api
from django.conf import settings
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


# 背景图统一要 16:9（约 1920x1080）：先用 aspectRatio 筛掉其他比例，再从一批候选里挑最接近 1920x1080 的那张。
BACKGROUND_SIZE = (1920, 1080)
BACKGROUND_ASPECT = 'gte1.777lte1.778'   # 16:9，比值四舍五入到三位小数，写法见 Lolicon 文档 aspectRatio


def _distance_to_1080p(item):
    width = item.get('width') or 0
    height = item.get('height') or 0
    return abs(width - BACKGROUND_SIZE[0]) + abs(height - BACKGROUND_SIZE[1])


@require_GET
def random_background(request):
    """随机背景的 Lolicon 图源：服务端代取，因为浏览器直连带 Origin 的请求会被它 403。"""
    # 标签过滤在 Blog/settings.py 的 BACKGROUND_TAGS 里留了位置，空列表就不传 tag。
    tags = [tag for tag in getattr(settings, 'BACKGROUND_TAGS', []) if tag]
    params = {
        'num': 20,
        'r18': 0,
        'size': ['regular', 'original'],
        'excludeAI': 'true',
        'aspectRatio': BACKGROUND_ASPECT,
    }
    if tags:
        params['tags'] = tags
    best, url = None, ''
    try:
        payload = lolicon_api.fetch(**params) or {}
        items = [item for item in (payload.get('data') or []) if item.get('urls')]
        best = min(items, key=_distance_to_1080p) if items else None
        if best:
            # 原图地址：选中的正好是 1920x1080 时拿到的就是 1920x1080，其余候选也都在 16:9 上
            url = best['urls'].get('original') or best['urls'].get('regular') or ''
    except Exception:
        logger.warning('Lolicon API 取图失败', exc_info=True)
        best, url = None, ''
    if not url:
        return JsonResponse({'ok': False, 'error': 'lolicon unavailable'}, status=502)
    data = {'ok': True, 'url': url}
    if best.get('width') and best.get('height'):
        data['width'], data['height'] = best['width'], best['height']
    return JsonResponse(data)


class ProjectListView(ListView):
    """全部项目；首页只放前三个。"""

    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['done_count'] = Project.objects.filter(status=Project.STATUS_DONE).count()
        return context
