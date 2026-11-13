
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [

    # LOGIN E SAÍDA
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(
            template_name='iern/login.html'
        ),
        name='login'
    ),

    path(
        'accounts/logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),

    # DASHBOARD
    path('', views.dashboard, name='dashboard'),

    # SALAS
    path('salas/', views.salas, name='salas'),
    path('salas/cadastrar/', views.sala_add, name='sala_add'),
    path('salas/<int:pk>/', views.sala_detalhe, name='sala_detalhe'),
    path('salas/editar/<int:pk>/', views.sala_edit, name='sala_edit'),
    path('salas/excluir/<int:pk>/', views.sala_delete, name='sala_delete'),

    # RESERVAS
    path('reservas/', views.reservas_geral, name='reservas_geral'),
    path('reservas/nova/', views.reserva_add, name='reserva_add'),
    path('minhas-reservas/', views.minhas_reservas, name='minhas_reservas'),
    path('reservas/cancelar/<int:pk>/', views.reserva_cancelar, name='reserva_cancelar'),
    path('historico/', views.historico, name='historico'),

    # NOTIFICAÇÕES
    path('notificacoes/', views.notificacoes, name='notificacoes'),
    path('notificacoes/ler/<int:pk>/', views.notificacao_ler, name='notificacao_ler'),
    path('notificacoes/ler-todas/', views.notificacoes_ler_todas, name='notificacoes_ler_todas'),

    # RANKING
    path('ranking/', views.ranking, name='ranking'),

    # CONFIGURAÇÕES
    path('configuracoes/', views.configuracoes, name='configuracoes'),

    # ADMINISTRAÇÃO
    path('administracao/', views.administracao, name='administracao'),

    # DIREÇÃO
    path('direcao/', views.direcao_list, name='direcao_list'),
    path('direcao/adicionar/', views.direcao_add, name='direcao_add'),
    path('direcao/visualizar/<int:pk>/', views.direcao_visu, name='direcao_visu'),
    path('direcao/editar/<int:pk>/', views.direcao_edit, name='direcao_edit'),
    path('direcao/excluir/<int:pk>/', views.direcao_delete, name='direcao_delete'),
]

