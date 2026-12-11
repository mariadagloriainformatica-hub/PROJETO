from django.contrib import admin
from .models import PerfilUsuario, Sala, Reserva, Notificacao

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('user', 'tipo', 'matricula', 'departamento', 'notif_email', 'notif_sistema')
    list_filter = ('tipo',)

@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'capacidade', 'restrita')

@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ('sala', 'usuario', 'data', 'horario_inicio', 'criado_em')
    list_filter = ('data', 'sala')

@admin.register(Notificacao)
class NotificacaoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'mensagem', 'lida', 'data_criacao')
