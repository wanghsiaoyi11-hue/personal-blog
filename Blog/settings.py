"""Django settings for the Blog project (Project 3 - personal blog)."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 部署（Render）时用环境变量覆盖；本地不设就保持原来的开发默认值。
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-=09j_6n()9k)h#b((6_b9$612w&23**_@dnln&6c4ku*!8-gb*')

DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
ALLOWED_HOSTS += [h.strip() for h in os.environ.get('ALLOWED_HOSTS', '').split(',') if h.strip()]
if os.environ.get('RENDER_EXTERNAL_HOSTNAME'):   # Render 自动注入的对外域名
    ALLOWED_HOSTS.append(os.environ['RENDER_EXTERNAL_HOSTNAME'])

CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()]
if os.environ.get('RENDER_EXTERNAL_HOSTNAME'):
    CSRF_TRUSTED_ORIGINS.append('https://' + os.environ['RENDER_EXTERNAL_HOSTNAME'])


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'blogs',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',   # DEBUG=False 时由它托管静态文件
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'Blog.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'blogs.context_processors.site_profile',
            ],
        },
    },
]

WSGI_APPLICATION = 'Blog.wsgi.application'


# Database

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization

LANGUAGE_CODE = 'zh-hans'

TIME_ZONE = 'Asia/Shanghai'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)

STATIC_URL = 'static/'

STATICFILES_DIRS = [BASE_DIR / 'static']

STATIC_ROOT = BASE_DIR / 'staticfiles'   # collectstatic 的落点，Whitenoise 从这里读

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}


# Authentication redirects

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'blogs:home'
LOGOUT_REDIRECT_URL = 'blogs:home'


# 生产环境（Render 上 DJANGO_DEBUG=0）的几个小加固；本地 DEBUG=True 不受影响。
if not DEBUG and os.environ.get('RENDER_EXTERNAL_HOSTNAME'):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# 站内署名与自我介绍：GitHub 上匿名展示时只改这一段即可。
SITE_PROFILE = {
    'name': '行间',
    'tagline': '写程序、课程作业和一点点读书笔记。',
    'bio': [
        '这里是我的个人博客。白天在教室和图书馆之间移动，晚上把学到的东西写下来。',
        '我最常写的三类内容是：Django 与 Web 开发的实践记录、数据结构与算法的整理，以及读书和电影留下的零碎想法。',
    ],
    'focus': ['语音文字', '代码编程', '艺术鉴赏', '读书笔记'],
}


# 随机背景里 Lolicon 图源的标签过滤，留空 = 不限制。
# 规则（照 api.lolicon.app/setu/v2 的 tag）：列表里每项之间是 AND（最多 3 项），
# 同一项里用 | 表示 OR（最多 20 个），不区分大小写。例：
#   BACKGROUND_TAGS = ['風景']                  # 只要带“風景/背景”类标签的
#   BACKGROUND_TAGS = ['風景', 'blue_sky|sky']  # 既要有风景，又要有蓝天
BACKGROUND_TAGS = ['yuri|百合|ゆり', 'ペタンコ|ぺたんこ|貧乳|微乳|つるぺた|ツルペタ|無乳|ぺったんこ|贫乳|平胸|微乳|ちっぱい|small_breasts|flat_chest']
