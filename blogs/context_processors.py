"""模板里到处可用的站内署名信息，来源是 settings.SITE_PROFILE。"""

from django.conf import settings


def site_profile(request):
    profile = dict(settings.SITE_PROFILE)
    profile.setdefault('initial', profile['name'][:1])
    return {
        'profile': profile,
    }
