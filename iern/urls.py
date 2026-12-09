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

    path(
    'usuarios/reativar/<int:pk>/',
    views.usuario_reativar,
    name='usuario_reativar'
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
    path('minhas_reservas/', views.minhas_reservas, name='minhas_reservas'),
    path('reservas/cancelar/<int:pk>/', views.reserva_cancelar, name='reserva_cancelar'),
    path('historico/', views.historico, name='historico'),

    # NOTIFICAÇÕES
    path('notificacoes/', views.notificacoes, name='notificacoes'),
    path('notificacoes/excluir/<int:pk>/', views.notificacao_excluir, name='notificacao_excluir'),
    path('notificacoes/excluir-todas/', views.notificacoes_excluir_todas, name='notificacoes_excluir_todas'),
    path('notificacoes/lixeira/', views.notificacoes_lixeira, name='notificacoes_lixeira'),
    path('notificacoes/restaurar/<int:pk>/', views.notificacao_restaurar, name='notificacao_restaurar'),
    # RANKING
    path('ranking/', views.ranking, name='ranking'),

    # CONFIGURAÇÕES
    path('configuracoes/', views.configuracoes, name='configuracoes'),
    
    # ADMINISTRAÇÃO
    path('usuarios/', views.gerenciar_usuarios, name='gerenciar_usuarios'),
    path('usuarios/novo/', views.usuario_add, name='usuario_add'),
    path('usuarios/editar/<int:pk>/', views.usuario_edit, name='usuario_edit'),
    path('usuarios/desativar/<int:pk>/', views.usuario_desativar, name='usuario_desativar'),

]