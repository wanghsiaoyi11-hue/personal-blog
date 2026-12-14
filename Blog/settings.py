"""Django settings for the Blog project (Project 3 - personal blog)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-=09j_6n()9k)h#b((6_b9$612w&23**_@dnln&6c4ku*!8-gb*'

DEBUG = True

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']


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


# Authentication redirects

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'blogs:home'
LOGOUT_REDIRECT_URL = 'blogs:home'


# 站内署名与自我介绍：GitHub 上匿名展示时只改这一段即可。
SITE_PROFILE = {
    'name': '作者名字',
    'tagline': '写程序、课程作业和一点点读书笔记。',
    'bio': [
        '这里是我的个人博客。白天在教室和图书馆之间移动，晚上把学到的东西写下来。',
        '我最常写的三类内容是：Django 与 Web 开发的实践记录、数据结构与算法的整理，以及读书和电影留下的零碎想法。',
    ],
    'focus': ['Django', 'Python', '数据结构', '读书笔记'],
    'location': '广东 · 广州',
}
