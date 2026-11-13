from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import PerfilUsuario, Direcao, Sala, Reserva, Notificacao
from .forms import DirecaoForm, SalaForm, ReservaForm


# =====================================================
# FUNÇÕES AUXILIARES
# =====================================================

def perfil_usuario(user):
    try:
        return user.perfil
    except PerfilUsuario.DoesNotExist:
        return None


def exige_perfil(user, *tipos):
    perfil = perfil_usuario(user)

    if user.is_superuser:
        return True

    if not perfil or perfil.tipo not in tipos:
        raise PermissionDenied

    return True


def somente_administracao(user):
    exige_perfil(user, 'ADM', 'DIRECAO')


def criar_notificacao(usuario, mensagem, remetente=None):
    perfil = perfil_usuario(usuario)

    if not perfil or perfil.notif_sistema:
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


# =====================================================
# 1. DASHBOARD
# =====================================================

@login_required
def dashboard(request):

    hoje = timezone.localdate()

    reservas_ativas = Reserva.objects.filter(
        cancelada=False
    )

    minhas_reservas = reservas_ativas.filter(
        usuario=request.user
    )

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
        'minhas_reservas': minhas_reservas.count(),
        'reservas_hoje': reservas_ativas.filter(data=hoje).count(),
        'proximas_reservas': proximas_reservas,
        'notificacoes_nao_lidas': Notificacao.objects.filter(
            usuario=request.user,
            lida=False
        ).count(),
    }

    return render(request, 'iern/dashboard.html', contexto)


# =====================================================
# 2. SALAS
# =====================================================

@login_required
def salas(request):

    lista_salas = Sala.objects.all().order_by('nome')

    return render(request, 'iern/salas.html', {
        'salas': lista_salas
    })


@login_required
def sala_detalhe(request, pk):

    sala = get_object_or_404(Sala, pk=pk)

    hoje = timezone.localdate()

    reservas = Reserva.objects.filter(
        sala=sala,
        data=hoje,
        cancelada=False
    ).select_related('usuario')

    horarios_ocupados = {
        reserva.horario_inicio: reserva
        for reserva in reservas
    }

    horarios = Reserva.HORARIOS_CHOICES

    return render(request, 'iern/sala_detalhe.html', {
        'sala': sala,
        'horarios': horarios,
        'horarios_ocupados': horarios_ocupados,
        'hoje': hoje,
    })


@login_required
def sala_add(request):

    exige_perfil(request.user, 'ADM', 'DIRECAO')

    if request.method == 'POST':
        form = SalaForm(request.POST)

        if form.is_valid():
            sala = form.save()

            messages.success(
                request,
                'Sala cadastrada com sucesso!'
            )

            return redirect('salas')

    else:
        form = SalaForm()

    return render(request, 'iern/sala_form.html', {
        'form': form,
        'titulo': 'Cadastrar sala'
    })


@login_required
def sala_edit(request, pk):

    exige_perfil(request.user, 'ADM', 'DIRECAO')

    sala = get_object_or_404(Sala, pk=pk)

    if request.method == 'POST':
        form = SalaForm(request.POST, instance=sala)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Sala atualizada com sucesso!'
            )

            return redirect('salas')

    else:
        form = SalaForm(instance=sala)

    return render(request, 'iern/sala_form.html', {
        'form': form,
        'sala': sala,
        'titulo': 'Editar sala'
    })


@login_required
def sala_delete(request, pk):

    exige_perfil(request.user, 'ADM', 'DIRECAO')

    sala = get_object_or_404(Sala, pk=pk)

    if request.method == 'POST':
        sala.delete()

        messages.success(
            request,
            'Sala excluída com sucesso!'
        )

        return redirect('salas')

    return render(request, 'iern/confirmar_exclusao.html', {
        'objeto': sala,
        'tipo': 'sala'
    })


# =====================================================
# 3. RESERVAR SALA
# =====================================================

@login_required
def reserva_add(request):

    if request.method == 'POST':

        form = ReservaForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            reserva = form.save()

            criar_notificacao(
                reserva.usuario,
                f'Sua reserva da sala {reserva.sala.nome} '
                f'para {reserva.data.strftime("%d/%m/%Y")} '
                f'foi realizada com sucesso.',
                request.user
            )

            messages.success(
                request,
                'Reserva realizada com sucesso!'
            )

            return redirect('minhas_reservas')

    else:
        form = ReservaForm(user=request.user)

    return render(request, 'iern/reserva_form.html', {
        'form': form,
        'titulo': 'Reservar sala'
    })


# =====================================================
# 4. RESERVAS GERAIS
# =====================================================

@login_required
def reservas_geral(request):

    reservas = Reserva.objects.filter(
        cancelada=False
    ).select_related(
        'sala', 'usuario'
    ).order_by(
        'data', 'horario_inicio'
    )

    data_filtro = request.GET.get('data')
    sala_filtro = request.GET.get('sala')

    if data_filtro:
        reservas = reservas.filter(data=data_filtro)

    if sala_filtro:
        reservas = reservas.filter(sala_id=sala_filtro)

    return render(request, 'iern/reservas_geral.html', {
        'reservas': reservas,
        'salas': Sala.objects.all(),
        'data_filtro': data_filtro,
        'sala_filtro': sala_filtro,
    })


# =====================================================
# 5. MINHAS RESERVAS
# =====================================================

@login_required
def minhas_reservas(request):

    reservas = Reserva.objects.filter(
        usuario=request.user,
        cancelada=False
    ).select_related(
        'sala'
    ).order_by(
        'data', 'horario_inicio'
    )

    return render(request, 'iern/minhas_reservas.html', {
        'reservas': reservas
    })


# =====================================================
# 6. CANCELAR RESERVA
# =====================================================

@login_required
@require_POST
def reserva_cancelar(request, pk):

    reserva = get_object_or_404(
        Reserva,
        pk=pk,
        cancelada=False
    )

    perfil = perfil_usuario(request.user)

    eh_direcao = (
        request.user.is_superuser or
        (perfil and perfil.tipo in ['ADM', 'DIRECAO'])
    )

    eh_dono = reserva.usuario_id == request.user.id

    if not eh_dono and not eh_direcao:
        raise PermissionDenied

    motivo = request.POST.get(
        'motivo_cancelamento', ''
    ).strip()

    if eh_direcao and not eh_dono and not motivo:
        messages.error(
            request,
            'A direção deve informar o motivo do cancelamento.'
        )
        return redirect('reservas_geral')

    registrar_cancelamento(
        reserva,
        request.user,
        motivo
    )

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

    return redirect('minhas_reservas' if eh_dono else 'reservas_geral')


# =====================================================
# 7. HISTÓRICO DE RESERVAS
# =====================================================

@login_required
def historico(request):

    reservas = Reserva.objects.filter(
        Q(data__lt=timezone.localdate()) |
        Q(cancelada=True)
    ).select_related(
        'sala',
        'usuario',
        'cancelada_por'
    )

    perfil = perfil_usuario(request.user)

    if not request.user.is_superuser and (
        not perfil or perfil.tipo == 'PROFESSOR'
    ):
        reservas = reservas.filter(usuario=request.user)

    reservas = reservas.order_by('-data', '-horario_inicio')

    return render(request, 'iern/historico.html', {
        'reservas': reservas
    })


# =====================================================
# 8. NOTIFICAÇÕES
# =====================================================

@login_required
def notificacoes(request):

    lista = Notificacao.objects.filter(
        usuario=request.user
    ).select_related(
        'remetente'
    ).order_by('-data_criacao')

    return render(request, 'iern/notificacoes.html', {
        'notificacoes': lista
    })


@login_required
@require_POST
def notificacao_ler(request, pk):

    notificacao = get_object_or_404(
        Notificacao,
        pk=pk,
        usuario=request.user
    )

    notificacao.lida = True
    notificacao.save(update_fields=['lida'])

    messages.success(
        request,
        'Notificação marcada como lida.'
    )

    return redirect('notificacoes')


@login_required
@require_POST
def notificacoes_ler_todas(request):

    Notificacao.objects.filter(
        usuario=request.user,
        lida=False
    ).update(lida=True)

    messages.success(
        request,
        'Todas as notificações foram marcadas como lidas.'
    )

    return redirect('notificacoes')


# =====================================================
# 9. RANKING DOS PROFESSORES
# =====================================================

@login_required
def ranking(request):

    hoje = timezone.localdate()

    mes = request.GET.get('mes', hoje.month)
    ano = request.GET.get('ano', hoje.year)

    try:
        mes = int(mes)
        ano = int(ano)

        if mes not in range(1, 13) or ano < 2000 or ano > 2100:
            raise ValueError

    except (ValueError, TypeError):
        mes = hoje.month
        ano = hoje.year

    professores = User.objects.filter(
        perfil__tipo='PROFESSOR',
        reservas__cancelada=False,
        reservas__data__month=mes,
        reservas__data__year=ano
    ).annotate(
        total_reservas=Count('reservas')
    ).order_by(
        '-total_reservas',
        'username'
    )[:3]

    return render(request, 'iern/ranking.html', {
        'ranking': professores,
        'mes': mes,
        'ano': ano,
    })


# =====================================================
# 10. CONFIGURAÇÕES DO USUÁRIO
# =====================================================

@login_required
def configuracoes(request):

    perfil = perfil_usuario(request.user)

    if not perfil:
        messages.error(
            request,
            'Seu usuário ainda não possui um perfil cadastrado.'
        )

        return redirect('dashboard')

    if request.method == 'POST':

        request.user.first_name = request.POST.get(
            'first_name', ''
        ).strip()

        request.user.last_name = request.POST.get(
            'last_name', ''
        ).strip()

        email = request.POST.get('email', '').strip()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=request.user.pk).exists():

            messages.error(
                request,
                'Este e-mail já está sendo utilizado.'
            )

        else:
            request.user.email = email

            request.user.save()

            perfil.notif_email = (
                request.POST.get('notif_email') == 'on'
            )

            perfil.notif_sistema = (
                request.POST.get('notif_sistema') == 'on'
            )

            perfil.save()

            messages.success(
                request,
                'Configurações atualizadas com sucesso!'
            )

            return redirect('configuracoes')

    return render(request, 'iern/configuracoes.html', {
        'perfil': perfil,
        'usuario': request.user
    })


# =====================================================
# 11. GERENCIAMENTO ADMINISTRATIVO
# =====================================================

@login_required
def administracao(request):

    somente_administracao(request.user)

    usuarios = User.objects.select_related(
        'perfil'
    ).all().order_by('username')

    return render(request, 'iern/administracao.html', {
        'usuarios': usuarios,
        'salas': Sala.objects.all(),
        'reservas': Reserva.objects.select_related(
            'sala', 'usuario'
        ).order_by('-data', '-horario_inicio'),
        'total_usuarios': usuarios.count(),
        'total_salas': Sala.objects.count(),
        'total_reservas': Reserva.objects.count(),
    })


# =====================================================
# 12. GERENCIAMENTO DA DIREÇÃO
# =====================================================

@login_required
def direcao_list(request):

    somente_administracao(request.user)

    direcoes = Direcao.objects.all().order_by('nome')

    return render(request, 'iern/direcao_list.html', {
        'direcoes': direcoes,
        'direcao': direcoes,
    })


@login_required
def direcao_visu(request, pk):

    somente_administracao(request.user)

    membro = get_object_or_404(Direcao, pk=pk)

    return render(request, 'iern/direcao_visu.html', {
        'membro': membro,
        'direcao': membro,
    })


@login_required
def direcao_add(request):

    somente_administracao(request.user)

    if request.method == 'POST':
        form = DirecaoForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Integrante da direção cadastrado com sucesso!'
            )

            return redirect('direcao_list')

    else:
        form = DirecaoForm()

    return render(request, 'iern/direcao_add.html', {
        'form': form
    })


@login_required
def direcao_edit(request, pk):

    somente_administracao(request.user)

    membro = get_object_or_404(Direcao, pk=pk)

    if request.method == 'POST':
        form = DirecaoForm(request.POST, instance=membro)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Dados atualizados com sucesso!'
            )

            return redirect('direcao_list')

    else:
        form = DirecaoForm(instance=membro)

    return render(request, 'iern/direcao_edit.html', {
        'form': form,
        'membro': membro
    })


@login_required
def direcao_delete(request, pk):

    exige_perfil(request.user, 'ADM')

    membro = get_object_or_404(Direcao, pk=pk)

    if request.method == 'POST':
        membro.delete()

        messages.success(
            request,
            'Integrante excluído com sucesso!'
        )

        return redirect('direcao_list')

    return render(request, 'iern/direcao_delete.html', {
        'membro': membro
    })