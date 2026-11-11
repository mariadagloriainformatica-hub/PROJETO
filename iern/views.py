from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import PerfilUsuario, Direcao
from .forms import DirecaoForm


def dashboard(request):
    return render(request, 'iern/dashboard.html', {})


def direcao_list(request):
    direcao = Direcao.objects.all().order_by('nome')
    return render(request, 'iern/direcao_list.html', {'direcao': direcao})


def direcao_visu(request, pk):
    direcao = get_object_or_404(Direcao, pk=pk)
    return render(request, 'iern/direcao_visu.html', {'membro': direcao})


def direcao_add(request):
    if request.method == 'POST':
        form = DirecaoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('direcao_list')
    else:
        form = DirecaoForm()

    return render(request, 'iern/direcao_add.html', {'form': form})


def direcao_edit(request, pk):
    membro = get_object_or_404(Direcao, pk=pk)

    if request.method == 'POST':
        form = DirecaoForm(request.POST, instance=membro)

        if form.is_valid():
            form.save()
            return redirect('direcao_list')

    else:
        form = DirecaoForm(instance=membro)

    return render(request, 'iern/direcao_edit.html', {
        'form': form,
        'membro': membro
    })


@login_required
def direcao_delete(request, pk):

    if not hasattr(request.user, 'perfil'):
        raise PermissionDenied

    if request.user.perfil.tipo != 'ADM':
        raise PermissionDenied

    membro = get_object_or_404(Direcao, pk=pk)

    if request.method == 'POST':
        membro.delete()
        return redirect('direcao_list')

    return render(request, 'iern/direcao_delete.html', {
        'membro': membro
    })