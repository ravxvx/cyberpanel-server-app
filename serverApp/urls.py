from django.urls import path

from . import views

# No app_name on purpose: the sidebar link uses {% url 'serverApp' %}.
urlpatterns = [
    path("", views.app, name="serverApp"),
    path("api/", views.api, name="serverAppApi"),
    path("<str:name>", views.pwa, name="serverAppPwa"),
]
