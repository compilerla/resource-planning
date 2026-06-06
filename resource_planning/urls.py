"""
Root URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/stable/topics/http/urls/
"""

import logging
import re

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

logger = logging.getLogger(__name__)

urlpatterns = []

if settings.RUNTIME_ENVIRONMENT() == settings.RUNTIME_ENVS.LOCAL:
    # serve user-uploaded media files
    #
    # the helper function `django.conf.urls.static.static` mentioned in
    # https://docs.djangoproject.com/en/stable/howto/static-files/#serving-files-uploaded-by-a-user-during-development
    # only works when settings.DEBUG = True, so here we add the URL pattern ourselves so it works regardless of DEBUG.
    prefix = settings.MEDIA_URL
    urlpatterns.extend(
        [re_path(r"^%s(?P<path>.*)$" % re.escape(prefix.lstrip("/")), serve, {"document_root": settings.MEDIA_ROOT})]
    )

urlpatterns.append(path("admin/", admin.site.urls))
urlpatterns.append(path("google_sso/", include("django_google_sso.urls", namespace="django_google_sso")))
