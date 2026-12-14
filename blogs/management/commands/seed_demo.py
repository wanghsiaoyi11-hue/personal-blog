"""一条命令准备好演示数据：一个超级用户、两个账号、两篇文章、几个项目。"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from blogs.models import BlogPost, Project

POSTS = [
    {
        'title': '第一次把 Django 跑起来：从 startproject 到第一条数据',
        'text': (
            '课程第三周要求做一个个人博客，我原本以为会卡在样式上，结果真正花时间的是把项目、应用、'

            '模型这三层的关系理清楚。记录一下整个过程，留给以后的我。\n\n'

            '第一步是建项目和应用。django-admin startproject Blog . 会在当前目录生成 manage.py 和一个与项目同名的包，'

            '之后用 python manage.py startapp blogs 生成应用。我一开始把两个名字写反了，路由一直找不到，'

            '后来才发现 INSTALLED_APPS 里注册的是应用名 blogs，而 ROOT_URLCONF 指向的是项目名的 urls。\n\n'

            '第二步是模型。文章的四个字段很朴素：标题、正文、发布时间、作者。date_added 用 auto_now_add，'

            '作者用外键指向 AUTH_USER_MODEL，这样换用户模型的时候不需要改代码。写完模型一定要 makemigrations 和 migrate，'

            '否则 admin 里会提示表格不存在。\n\n'

            '第三步是 admin。users 和 blogs 都注册进后台之后，我终于可以在网页上写第一篇文章，'

            '而不是在 shell 里敲命令。那一刻感觉这个博客真的开始活过来了。'
        ),
    },
    {
        'title': '让登录用户只改自己的文章：三个视图类的取舍',
        'text': (
            '作业要求很清楚：游客能读所有文章，但新增和编辑要登录；作者能改自己的文章，别人改要被拒绝。'

            '我把所有入口都做成类视图，中间踩的第一个坑是校验的顺序。\n\n'

            '需要先判断有没有登录，再判断是不是作者。如果把 UserPassesTestMixin 放在 LoginRequiredMixin 前面，'

            '未登录的游客会收到 403，而不是被送去登录页；反过来写，才是先登录再验身份。'

            'MRO 的顺序在这件事上就是行为本身。\n\n'

            '第二个坑是“在表单被处理之前判断”。test_func 在 dispatch 阶段执行，拿到对象就比对 owner，'

            '不符合的请求根本进不到表单校验，POST 上来的内容也不会写库。'

            '我特意用两个账号试了一遍：另一账号提交编辑请求，数据库里的标题纹丝不动。\n\n'

            '最后是失败的体验。默认的 403 页面太像报错了，我写了一个小页面，告诉对方这篇文章属于谁，'

            '并给出回首页的链接。安全逻辑不变，但人看起来舒服很多。'
        ),
    },
]

PROJECTS = [
    {
        'title': '个人博客系统',
        'subtitle': '课程作业：Django 实现可读可写的个人博客，含登录与作者权限。',
        'description': '项目三的完整实现：文章模型、后台管理、新建与编辑表单、作者权限校验，'
                       '以及这一套清淡偏暖的排版。',
        'tech': 'Django、SQLite、HTML/CSS',
        'repo_url': 'https://github.com/wanghsiaoyi11-hue/personal-blog',
        'accent': Project.ACCENT_SAND,
        'status': Project.STATUS_DONE,
        'sort_order': 1,
    },
    {
        'title': '中古音反演器',
        'subtitle': '数据结构实验：用哈希表把反切上下字映射回声韵调。',
        'description': '把字符切分、反切表索引和候选排序串成一条流水线，表用哈希存储，'
                       '查询从线性查找降到常数级。',
        'tech': 'Python、哈希表、文本处理',
        'repo_url': 'https://github.com/wanghsiaoyi11-hue/middle-chinese',
        'accent': Project.ACCENT_SAGE,
        'status': Project.STATUS_DONE,
        'sort_order': 2,
    },
    {
        'title': '下一个项目 · 待添加',
        'subtitle': '这个位置留给正在构思的新作品，写好后在后台加一条就会出现在这里。',
        'description': '项目展示位是后台可维护的：登录 /admin/ 新增一条 Project，勾选“在首页展示”，'
                       '填写项目名、简介、技术栈和链接即可。',
        'tech': '待定',
        'accent': Project.ACCENT_MIST,
        'status': Project.STATUS_PLANNED,
        'sort_order': 3,
    },
]


class Command(BaseCommand):
    help = '创建超级用户、两个演示账号、两篇文章和项目展示数据（可重复执行）。'

    def handle(self, *args, **options):
        User = get_user_model()

        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@example.com', 'is_staff': True, 'is_superuser': True},
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password('admin12345')
        admin.save()
        self.stdout.write(self.style.SUCCESS('超级用户 admin / admin12345 就绪'))

        mina, _ = User.objects.get_or_create(username='mina', defaults={'first_name': 'Mina'})
        kai, _ = User.objects.get_or_create(username='kai', defaults={'first_name': 'Kai'})
        for user in (mina, kai):
            user.set_password('blogpass123')
            user.save()
        self.stdout.write(self.style.SUCCESS('演示账号 mina、kai / blogpass123 就绪'))

        for payload in POSTS:
            post, created = BlogPost.objects.get_or_create(
                title=payload['title'],
                defaults={'text': payload['text'], 'owner': mina},
            )
            post.text = payload['text']
            post.owner = mina
            post.save()
            self.stdout.write('文章：%s' % post.title)

        for payload in PROJECTS:
            Project.objects.update_or_create(title=payload['title'], defaults=payload)
        self.stdout.write(self.style.SUCCESS('项目展示数据就绪（共 %d 条）' % Project.objects.count()))
