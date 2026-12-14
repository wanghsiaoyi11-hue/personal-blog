from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import render
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import BlogPostForm
from .models import BlogPost, Project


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


class ProjectListView(ListView):
    """全部项目；首页只放前三个。"""

    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['done_count'] = Project.objects.filter(status=Project.STATUS_DONE).count()
        return context
