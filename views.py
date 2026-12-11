from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.utils import timezone
import datetime
from datetime import timedelta
from django.views.decorators.http import require_POST
from .models import PerfilUsuario, Sala, Reserva, Notificacao
from .forms import (SalaForm, ReservaForm, UsuarioCadastroForm, UsuarioEdicaoForm)
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

# FUNÇÕES AUXILIARES
def perfil_usuario(user):
    try:
        return user.perfil
    except PerfilUsuario.DoesNotExist:
        return None

def login_perfil_required(view_func):
    @login_required
    @wraps(view_func)
    def verificar_perfil(request, *args, **kwargs):
        if not request.user.is_superuser and not perfil_usuario(request.user):
            raise PermissionDenied(
                'Seu usuário não possui um perfil cadastrado.'
            )
        return view_func(request, *args, **kwargs)
    return verificar_perfil

def exige_perfil(user, *tipos):
    if user.is_superuser:
        return True
    perfil = perfil_usuario(user)
    if not perfil or perfil.tipo not in tipos:
        raise PermissionDenied
    return True

def somente_administracao(user):
    exige_perfil(user, 'ADM')

def criar_notificacao(usuario, mensagem, remetente=None):
    perfil = perfil_usuario(usuario)
    if perfil and perfil.notif_sistema:
        Notificacao.objects.create(
            usuario=usuario,
            mensagem=mensagem,
            remetente=remetente
        )

def registrar_cancelamento(reserva, usuario, motivo=''):
    reserva.cancelada = True
    reserva.motivo_cancelamento = motivo
    reserva.cancelada_por = usuario
    reserva.cancelada_em = timezone.now()
    reserva.save()

# 1. DASHBOARD
@login_perfil_required
def dashboard(request):
    hoje = timezone.localdate()
    reservas_ativas = Reserva.objects.filter(cancelada=False)
    proximas_reservas = reservas_ativas.filter(
        data__gte=hoje
    ).select_related(
        'sala', 'usuario'
    ).order_by(
        'data', 'horario_inicio'
    )[:8]
    contexto = {
        'total_salas': Sala.objects.count(),
        'total_reservas': reservas_ativas.count(),
        'minhas_reservas': reservas_ativas.filter(
            usuario=request.user
        ).count(),
        'reservas_hoje': reservas_ativas.filter(data=hoje).count(),
        'proximas_reservas': proximas_reservas,
    }
    return render(request, 'iern/dashboard.html', contexto)

# 2. SALAS
@login_perfil_required
def salas(request):
    lista_salas = Sala.objects.filter(ativa=True).order_by('nome')
    return render(request, 'iern/salas.html', {
        'salas': lista_salas
    })

@login_perfil_required
def sala_detalhe(request, pk):
    sala = get_object_or_404(Sala, pk=pk)

    hoje = timezone.localdate()
    data_selecionada = request.GET.get('data')

    if data_selecionada:
        try:
            data_selecionada = datetime.datetime.strptime(
                data_selecionada, '%Y-%m-%d'
            ).date()
        except ValueError:
            data_selecionada = hoje
    else:
        data_selecionada = hoje

    reservas = Reserva.objects.filter(
        sala=sala,
        data=data_selecionada,
        cancelada=False
    ).select_related('usuario')

    horarios_grade = Reserva.HORARIOS_CHOICES
    horarios_ocupados = {}

    for reserva in reservas:
        indices = [
            valor for valor, descricao in horarios_grade
        ]

        indice_inicio = indices.index(reserva.horario_inicio)

        for i in range(
            indice_inicio,
            indice_inicio + reserva.quantidade_horarios
        ):
            if i < len(horarios_grade):
                horario = horarios_grade[i][0]
                horarios_ocupados[horario] = reserva

    horarios = []

    for valor, descricao in horarios_grade:
        horarios.append({
            'horario': descricao,
            'reserva': horarios_ocupados.get(valor)
        })

    return render(request, 'iern/sala_detalhe.html', {
        'sala': sala,
        'horarios': horarios,
        'data_selecionada': data_selecionada,
        'hoje': hoje,
    })


@login_perfil_required
def sala_add(request):
    exige_perfil(request.user, 'ADM')
    if request.method == 'POST':
        form = SalaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Sala cadastrada com sucesso!')
            return redirect('salas')
    else:
        form = SalaForm()
    return render(request, 'iern/formulario.html', {
        'form': form,
        'titulo': 'Cadastrar sala'
    })

@login_perfil_required
def sala_edit(request, pk):
    exige_perfil(request.user, 'ADM')
    sala = get_object_or_404(Sala, pk=pk)
    if request.method == 'POST':
        form = SalaForm(request.POST, instance=sala)
        if form.is_valid():
            form.save()
            messages.success(request, 'Sala atualizada com sucesso!')
            return redirect('salas')
    else:
        form = SalaForm(instance=sala)
    return render(request, 'iern/formulario.html', {
        'form': form,
        'sala': sala,
        'titulo': 'Editar sala'
    })

@login_perfil_required
def sala_delete(request, pk):
    exige_perfil(request.user, 'ADM')
    sala = get_object_or_404(Sala, pk=pk)

    if request.method == 'POST':
        sala.ativa = False
        sala.save(update_fields=['ativa'])
        messages.success(request, 'Sala excluída com sucesso!')
        return redirect('salas')

    return render(request, 'iern/confirmar_exclusao.html', {
        'objeto': sala,
        'tipo': 'sala'
    })

@login_perfil_required
def reserva_add(request):
    sala_id = request.GET.get('sala')

    if request.method == 'POST':
        form = ReservaForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():
            reservas = form.save()

            messages.success(
                request,
                'Reserva realizada com sucesso!'
            )

            return redirect('minhas_reservas')

    else:
        form = ReservaForm(
            user=request.user,
            initial={'sala': sala_id} if sala_id else None
        )

    return render(request, 'iern/formulario.html', {
        'form': form,
        'titulo': 'Reservar sala',
        'horarios_disponiveis': Reserva.HORARIOS_CHOICES
    })


@login_perfil_required
def reservas_geral(request):
    hoje = timezone.localdate()

    reservas = Reserva.objects.filter(
        cancelada=False,
        data__gte=hoje
    ).select_related(
        'sala', 'usuario'
    ).order_by('data', 'horario_inicio')

    data_filtro = request.GET.get('data')
    sala_filtro = request.GET.get('sala')

    if data_filtro:
        reservas = reservas.filter(data=data_filtro)

    if sala_filtro:
        reservas = reservas.filter(sala_id=sala_filtro)

    return render(request, 'iern/reservas_geral.html', {
        'reservas': reservas,
        'salas': Sala.objects.filter(ativa=True).order_by('nome'),
        'data_filtro': data_filtro,
        'sala_filtro': sala_filtro,
    })


@login_perfil_required
def minhas_reservas(request):
    hoje = timezone.localdate()

    reservas = Reserva.objects.filter(
        usuario=request.user,
        cancelada=False,
        data__gte=hoje
    ).select_related(
        'sala'
    ).order_by('data', 'horario_inicio')

    return render(request, 'iern/minhas_reservas.html', {
        'reservas': reservas
    })


@login_perfil_required
@require_POST
def reserva_cancelar(request, pk):
    reserva = get_object_or_404(
        Reserva,
        pk=pk,
        cancelada=False
    )

    perfil = perfil_usuario(request.user)

    eh_adm = (
        request.user.is_superuser or
        (perfil and perfil.tipo == 'ADM')
    )

    eh_dono = reserva.usuario_id == request.user.id

    # Verificar permissão
    if not eh_dono and not eh_adm:
        raise PermissionDenied

    motivo = request.POST.get(
        'motivo_cancelamento', ''
    ).strip()

    # A administração precisa informar o motivo
    # ao cancelar uma reserva de outro professor.
    if eh_adm and not eh_dono and not motivo:
        messages.error(
            request,
            'A administração deve informar o motivo do cancelamento.'
        )
        return redirect('reservas_geral')

    # Registrar o cancelamento
    registrar_cancelamento(
        reserva,
        request.user,
        motivo
    )

    # Criar notificação somente para o usuário responsável
    if eh_adm and not eh_dono:
        criar_notificacao(
            reserva.usuario,
            (
                f'A administração cancelou sua reserva da sala '
                f'{reserva.sala.nome}, no dia '
                f'{reserva.data.strftime("%d/%m/%Y")}, '
                f'às {reserva.horario_inicio}. '
                f'Motivo: {motivo}'
            ),
            request.user
        )
    else:
        criar_notificacao(
            reserva.usuario,
            f'A reserva da sala {reserva.sala.nome}, '
            f'do dia {reserva.data.strftime("%d/%m/%Y")}, '
            f'foi cancelada. {motivo}',
            request.user
        )

    messages.success(
        request,
        'Reserva cancelada com sucesso!'
    )

    return redirect(
        'minhas_reservas' if eh_dono else 'reservas_geral'
    )
# 4. HISTÓRICO
@login_perfil_required
def historico(request):
    reservas = Reserva.objects.filter(
        Q(data__lt=timezone.localdate()) | Q(cancelada=True)
    ).select_related(
        'sala', 'usuario', 'cancelada_por'
    )
    perfil = perfil_usuario(request.user)
    if not request.user.is_superuser and perfil.tipo == 'PROFESSOR':
        reservas = reservas.filter(usuario=request.user)
    reservas = reservas.order_by('-data', '-horario_inicio')
    return render(request, 'iern/historico.html', {
        'reservas': reservas
        
    })

# 5. NOTIFICAÇÕES
@login_perfil_required
def notificacoes(request):
    lista = Notificacao.objects.filter(
        usuario=request.user,
        na_lixeira=False
    ).select_related('remetente').order_by('-data_criacao')

    return render(request, 'iern/notificacoes.html', {
        'notificacoes': lista
    })
@login_perfil_required
@require_POST
def notificacao_excluir(request, pk):
    notificacao = get_object_or_404(
        Notificacao,
        pk=pk,
        usuario=request.user,
        na_lixeira=False
    )

    notificacao.na_lixeira = True
    notificacao.save(update_fields=['na_lixeira'])

    messages.success(request, 'Notificação movida para a lixeira.')
    return redirect('notificacoes')


@login_perfil_required
@require_POST
def notificacoes_excluir_todas(request):
    Notificacao.objects.filter(
        usuario=request.user,
        na_lixeira=False
    ).update(na_lixeira=True)

    messages.success(request, 'Notificações movidas para a lixeira.')
    return redirect('notificacoes')


@login_perfil_required
def notificacoes_lixeira(request):
    lista = Notificacao.objects.filter(
        usuario=request.user,
        na_lixeira=True
    ).select_related('remetente').order_by('-data_criacao')

    return render(request, 'iern/notificacoes_lixeira.html', {
        'notificacoes': lista
    })


@login_perfil_required
@require_POST
def notificacao_restaurar(request, pk):
    notificacao = get_object_or_404(
        Notificacao,
        pk=pk,
        usuario=request.user,
        na_lixeira=True
    )

    notificacao.na_lixeira = False
    notificacao.save(update_fields=['na_lixeira'])

    messages.success(request, 'Notificação restaurada.')
    return redirect('notificacoes_lixeira')

# 6. RANKING
@login_perfil_required
def ranking(request):
    hoje = timezone.localdate()
    periodo = request.GET.get('periodo', 'mes')

    # Define o intervalo de datas
    if periodo == 'semana':
        inicio = hoje - timedelta(days=hoje.weekday())
        fim = inicio + timedelta(days=6)

    elif periodo == 'ano':
        inicio = hoje.replace(month=1, day=1)
        fim = hoje.replace(month=12, day=31)

    else:
        periodo = 'mes'
        inicio = hoje.replace(day=1)
        proximo_mes = inicio.replace(day=28) + timedelta(days=4)
        fim = proximo_mes.replace(day=1) - timedelta(days=1)

    # Filtros comuns para os rankings
    filtro_periodo = Q(
        reservas__cancelada=False,
        reservas__data__gte=inicio,
        reservas__data__lte=fim
    )

    # Ranking geral dos professores
    professores = User.objects.filter(
        perfil__tipo='PROFESSOR'
    ).annotate(
        total_horarios=Sum(
            'reservas__quantidade_horarios',
            filter=filtro_periodo
        )
    ).filter(
        total_horarios__gt=0
    ).order_by(
        '-total_horarios', 'username'
    )[:3]

    # Ranking dos professores por sala
    salas_ranking = []

    salas = Sala.objects.filter(ativa=True).order_by('nome')

    for sala in salas:
        ranking_sala = User.objects.filter(
            perfil__tipo='PROFESSOR'
        ).annotate(
            total_horarios=Sum(
                'reservas__quantidade_horarios',
                filter=filtro_periodo & Q(reservas__sala=sala)
            )
        ).filter(
            total_horarios__gt=0
        ).order_by(
            '-total_horarios', 'username'
        )[:3]

        if ranking_sala:
            salas_ranking.append({
                'sala': sala,
                'ranking': ranking_sala
            })

    return render(request, 'iern/ranking.html', {
        'ranking': professores,
        'salas_ranking': salas_ranking,
        'periodo': periodo,
    })



@login_perfil_required
def configuracoes(request):
    perfil = perfil_usuario(request.user)

    if request.method == 'POST':
        acao = request.POST.get('acao')

        # ATUALIZAR PERFIL
        if acao == 'perfil':
            request.user.first_name = request.POST.get('nome', '').strip()
            request.user.last_name = request.POST.get('sobrenome', '').strip()

            email = request.POST.get('email', '').strip()

            email_em_uso = User.objects.filter(
                email__iexact=email
            ).exclude(pk=request.user.pk).exists()

            if email_em_uso:
                messages.error(
                    request,
                    'Este e-mail já está sendo utilizado.'
                )
            else:
                request.user.email = email
                request.user.save()

                if perfil:
                    perfil.notif_sistema = (
                        request.POST.get('notif_sistema') == 'on'
                    )
                    perfil.save()

                messages.success(
                    request,
                    'Configurações atualizadas com sucesso!'
                )
                return redirect('configuracoes')

        # ALTERAR SENHA
        elif acao == 'senha':
            senha_atual = request.POST.get('senha_atual', '')
            nova_senha = request.POST.get('nova_senha', '')
            confirmar_senha = request.POST.get('confirmar_senha', '')

            if not request.user.check_password(senha_atual):
                messages.error(request, 'A senha atual está incorreta.')

            elif nova_senha != confirmar_senha:
                messages.error(
                    request,
                    'A confirmação da nova senha não corresponde.'
                )

            else:
                try:
                    validate_password(nova_senha, request.user)

                except ValidationError as erro:
                    for mensagem in erro.messages:
                        messages.error(request, mensagem)

                else:
                    request.user.set_password(nova_senha)
                    request.user.save()

                    update_session_auth_hash(request, request.user)

                    messages.success(
                        request,
                        'Senha alterada com sucesso!'
                    )
                    return redirect('configuracoes')

    return render(request, 'iern/configuracoes.html', {
        'perfil': perfil,
        'usuario': request.user
    })


# 8. GERENCIAMENTO DE USUÁRIOS

@login_perfil_required
def gerenciar_usuarios(request):
    somente_administracao(request.user)

    usuarios = User.objects.filter(
        perfil__isnull=False,
        perfil__oculto=False,
        is_superuser=False
    ).select_related('perfil').order_by('username')

    return render(request, 'iern/gerenciar_usuarios.html', {
        'usuarios': usuarios,
    })

@login_perfil_required
def usuario_add(request):
    somente_administracao(request.user)

    if request.method == 'POST':
        form = UsuarioCadastroForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Usuário cadastrado com sucesso!'
            )
            return redirect('gerenciar_usuarios')
    else:
        form = UsuarioCadastroForm()

    return render(request, 'iern/formulario.html', {
        'form': form,
        'titulo': 'Cadastrar usuário'
    })


@login_perfil_required
def usuario_edit(request, pk):
    somente_administracao(request.user)

    usuario = get_object_or_404(
        User.objects.filter(
            perfil__isnull=False,
            is_superuser=False
        ),
        pk=pk
    )

    if request.method == 'POST':
        form = UsuarioEdicaoForm(
            request.POST,
            instance=usuario,
            pode_alterar_senha=request.user.is_superuser
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Usuário atualizado com sucesso!'
            )
            return redirect('gerenciar_usuarios')
    else:
        form = UsuarioEdicaoForm(
            instance=usuario,
            pode_alterar_senha=request.user.is_superuser
        )

    return render(request, 'iern/formulario.html', {
        'form': form,
        'titulo': 'Editar usuário'
    })


@login_perfil_required
@require_POST
def usuario_desativar(request, pk):
    somente_administracao(request.user)
    usuario = get_object_or_404(
        User.objects.filter(
            perfil__isnull=False,
            is_superuser=False
        ),
        pk=pk
    )
    if usuario.pk == request.user.pk:
        messages.error(
            request,
            'Você não pode desativar sua própria conta.'
        )
        return redirect('gerenciar_usuarios')
    usuario.is_active = False
    usuario.save(update_fields=['is_active'])
    messages.success(
        request,
        'Usuário desativado com sucesso!'
    )
    return redirect('gerenciar_usuarios')

@login_perfil_required
@require_POST
def usuario_reativar(request, pk):
    somente_administracao(request.user)

    usuario = get_object_or_404(
        User.objects.filter(
            perfil__isnull=False,
            is_superuser=False
        ),
        pk=pk
    )

    usuario.is_active = True
    usuario.save(update_fields=['is_active'])

    messages.success(
        request,
        'Usuário reativado com sucesso!'
    )

    return redirect('gerenciar_usuarios')
@login_perfil_required
@require_POST
def usuario_ocultar(request, pk):
    somente_administracao(request.user)

    usuario = get_object_or_404(
        User.objects.filter(
            perfil__isnull=False,
            is_superuser=False
        ),
        pk=pk
    )

    if usuario.pk == request.user.pk:
        messages.error(
            request,
            'Você não pode ocultar seu próprio perfil.'
        )
        return redirect('gerenciar_usuarios')

    usuario.perfil.oculto = True
    usuario.perfil.save(update_fields=['oculto'])

    messages.success(
        request,
        'Perfil ocultado da listagem com sucesso!'
    )

    return redirect('gerenciar_usuarios')