from django import forms
from django.db.models import Q
from django.core.exceptions import ValidationError
from .models import Direcao, Sala, Reserva


# =====================================================
# FORMULÁRIO DE CADASTRO DA DIREÇÃO
# =====================================================

class DirecaoForm(forms.ModelForm):

    class Meta:
        model = Direcao

        fields = [
            'nome',
            'telefone',
            'cpf',
            'data_de_nascimento',
            'email',
            'endereco',
            'cargo',
            'setor',
            'data_ingresso',
            'situacao',
        ]

        widgets = {
            'data_de_nascimento': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),
            'data_ingresso': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),
            'endereco': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }


# =====================================================
# FORMULÁRIO DE CADASTRO DE SALAS
# =====================================================

class SalaForm(forms.ModelForm):

    class Meta:
        model = Sala
        fields = [
            'nome',
            'descricao',
            'capacidade',
            'restrita',
            'autorizados',
        ]

        widgets = {
            'nome': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'descricao': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'capacidade': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 1}
            ),
            'restrita': forms.CheckboxInput(),
            'autorizados': forms.SelectMultiple(
                attrs={'class': 'form-control'}
            ),
        }


# =====================================================
# FORMULÁRIO DE RESERVAS
# =====================================================

class ReservaForm(forms.ModelForm):

    class Meta:
        model = Reserva
        fields = [
            'sala',
            'data',
            'horario_inicio',
        ]

        widgets = {
            'sala': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'data': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
            'horario_inicio': forms.Select(
                attrs={'class': 'form-control'}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        # Professores só visualizam salas públicas
        # ou salas para as quais possuem autorização.
        if user and hasattr(user, 'perfil'):

            if user.perfil.tipo in ['DIRECAO', 'ADM']:
                self.fields['sala'].queryset = Sala.objects.all()

            else:
                self.fields['sala'].queryset = Sala.objects.filter(
                    forms.models.Q(restrita=False) |
                    forms.models.Q(autorizados=user.perfil)
                ).distinct()

        else:
            self.fields['sala'].queryset = Sala.objects.filter(
    Q(restrita=False) |
    Q(autorizados=user.perfil)
).distinct()


    def clean(self):
        dados = super().clean()

        sala = dados.get('sala')
        data = dados.get('data')
        horario = dados.get('horario_inicio')

        if sala and data and horario:

            conflito = Reserva.objects.filter(
                sala=sala,
                data=data,
                horario_inicio=horario,
                cancelada=False
            )

            if self.instance.pk:
                conflito = conflito.exclude(pk=self.instance.pk)

            if conflito.exists():
                raise ValidationError(
                    'Esta sala já está reservada nesse dia e horário.'
                )

        return dados

    def save(self, commit=True):
        reserva = super().save(commit=False)

        if self.user:
            reserva.usuario = self.user

        if commit:
            reserva.save()
            self.save_m2m()

        return reserva
