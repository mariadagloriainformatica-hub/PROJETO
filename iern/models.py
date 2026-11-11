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
        ('DIRECAO', 'Direção'),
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

    def __str__(self):
        nome = self.user.get_full_name() or self.user.username
        return f'{nome} ({self.get_tipo_display()})'

# 2. DADOS DA DIREÇÃO
class Direcao(models.Model):

    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=20)
    cpf = models.CharField(max_length=14, unique=True)
    data_de_nascimento = models.DateField()
    email = models.EmailField(unique=True)
    endereco = models.TextField()

    cargo = models.CharField(max_length=100)
    setor = models.CharField(max_length=100)
    data_ingresso = models.DateField()

    SITUACAO_CHOICES = [
        ('ATIVO', 'Ativo'),
        ('INATIVO', 'Inativo'),
    ]

    situacao = models.CharField(
        max_length=10,
        choices=SITUACAO_CHOICES,
        default='ATIVO'
    )

    def __str__(self):
        return self.nome
# 3. SALAS
class Sala(models.Model):

    nome = models.CharField(max_length=50, unique=True)

    descricao = models.TextField(
        help_text='Descrição dos equipamentos disponíveis'
    )

    capacidade = models.PositiveIntegerField(default=30)

    restrita = models.BooleanField(
        default=False,
        help_text='Apenas usuários autorizados podem reservar'
    )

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
        ('08:00', '8h às 9h'),
        ('09:00', '9h às 10h'),
        ('10:00', '10h às 11h'),
        ('11:00', '11h às 12h'),
        ('12:00', '12h às 13h'),
        ('13:00', '13h às 14h'),
        ('14:00', '14h às 15h'),
        ('15:00', '15h às 16h'),
        ('16:00', '16h às 17h'),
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

    data_criacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f'Notificação para {self.usuario.username} - '
            f'{self.data_criacao.strftime("%d/%m/%Y")}'
        )
