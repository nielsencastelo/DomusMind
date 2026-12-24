from django.urls import path

from ponte import views

urlpatterns = [
    path('', views.situacao),
    path('alexa/', views.alexa),
    path('casa/buscar/', views.buscar),
    path('casa/responder/', views.responder),
]
