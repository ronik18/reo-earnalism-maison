from django.urls import path

from . import views

urlpatterns = [
    path('funnel/events', views.funnel_events),
    path('me/pass-interest', views.pass_interest),
]
