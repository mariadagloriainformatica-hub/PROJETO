from django.urls import path
from . import views
urlpatterns = [

path('', views.dashboard, name='dashboard'),
path('direcao_list/', views.direcao_list, name='professores_list'),
path('direcao/<int:pk>/', views.direcao_visu, name='direcao_visu'),
path('direcao/add/', views.direcao_add, name='direcao_add'),
path('direcao/edit/<int:pk>/', views.direcao_edit, name='direcao_edit'),
path('direcao/delete/<int:pk>/', views.direcao_delete, name='direcao_delete'),

]

