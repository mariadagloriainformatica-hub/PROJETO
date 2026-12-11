from django.db import models
from django.db.models import Q
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
import datetime


# 1. PERFIL DOS USUÁRIOS
class PerfilUsuario(models.Model):

    TIPO_USUARIO = [
        ('PROFESSOR', 'Professor'),
        ('ADM', 'Administrador'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='perfil'
    )

    tipo = models.CharField(
        max_length=10,
        choices=TIPO_USUARIO,
        default='PROFESSOR'
    )

    matricula = models.CharField(max_length=20, unique=True)
    departamento = models.CharField(max_length=100, blank=True, null=True)

    notif_email = models.BooleanField(
        default=True,
        verbose_name='Notificações por E-mail'
    )

    notif_sistema = models.BooleanField(
        default=True,
        verbose_name='Notificações no Sistema'
    )
    oculto = models.BooleanField(default=False)
    def __str__(self):
        nome = self.user.get_full_name() or self.user.username
        return f'{nome} ({self.get_tipo_display()})'

# 3. SALAS
class Sala(models.Model):

    nome = models.CharField(max_length=50, unique=True)

    descricao = models.TextField(
        help_text='Descrição dos equipamentos disponíveis'
    )

    capacidade = models.PositiveIntegerField(default=30)

    restrita = models.BooleanField(default=False,help_text='Apenas usuários autorizados podem reservar')
    ativa = models.BooleanField(default=True)

    autorizados = models.ManyToManyField(
        PerfilUsuario,
        blank=True,
        related_name='salas_autorizadas',
        help_text='Usuários autorizados a reservar esta sala'
    )

    def __str__(self):
        return self.nome


# 4. RESERVAS
class Reserva(models.Model):

    HORARIOS_CHOICES = [
        ('07:00', '07h às 07:50h'),
        ('07:50', '07:50h às 08:40h'),
        ('08:40', '08:40h às 09:30h'),
        ('09:50', '09:50h às 10:40h'),
        ('10:40', '10:40h às 11:30h'),
        ('11:30', '11:30h às 12:20h'),
        ('13:00', '13h às 13:50h'),
        ('13:50', '13:50h às 14:40h'),
        ('14:40', '14:40h às 15:30h'),
        ('15:50', '15:50h às 16:40h'),
        ('16:40', '16:40h às 17:30h'),
        ('17:30', '17:30h às 18:20h'),
        ('18:20', '18:20h às 19:10h'),
        ('19:10', '19:10h às 20:00h'),
        ('20:00', '20:00h às 20:50h'),
        ('20:50', '20:50h às 21:40h'),
        ('21:40', '21:40h às 22:30h'),
        

    ]

    sala = models.ForeignKey(
        Sala,
        on_delete=models.CASCADE,
        related_name='reservas'
        
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reservas'
    )

    data = models.DateField()

    horario_inicio = models.CharField(
        max_length=5,
        choices=HORARIOS_CHOICES
    )

    quantidade_horarios = models.PositiveSmallIntegerField(default=1)
    
    criado_em = models.DateTimeField(auto_now_add=True)

    # Controle de cancelamento
    cancelada = models.BooleanField(default=False)

    motivo_cancelamento = models.TextField(
        blank=True,
        null=True
    )

    cancelada_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservas_canceladas'
    )

    cancelada_em = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ['data', 'horario_inicio']

        constraints = [
            models.UniqueConstraint(
                fields=['sala', 'data', 'horario_inicio'],
                condition=Q(cancelada=False),
                name='reserva_ativa_unica'
            )
        ]

    def clean(self):
        hoje = timezone.localdate()
        limite_maximo = hoje + datetime.timedelta(days=7)

        if self.data:
            if self.data < hoje:
                raise ValidationError(
                    'Não é possível realizar reservas em datas passadas.'
                )

            if self.data > limite_maximo:
                raise ValidationError(
                    'As reservas só podem ser realizadas com até 7 dias de antecedência.'
                )

    def __str__(self):
        return (
            f'{self.sala.nome} - {self.data} '
            f'({self.horario_inicio}) por {self.usuario.username}'
        )


# 5. NOTIFICAÇÕES

class Notificacao(models.Model):

    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notificacoes'
    )

    remetente = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notificacoes_enviadas'
    )

    mensagem = models.TextField()

    lida = models.BooleanField(default=False)

    na_lixeira = models.BooleanField(default=False)

    data_criacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f'Notificação para {self.usuario.username} - '
            f'{self.data_criacao.strftime("%d/%m/%Y")}'
        )
