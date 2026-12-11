from django import forms
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Sala, Reserva, PerfilUsuario
import datetime
from django.utils import timezone
from django.contrib.auth.password_validation import validate_password
# FORMULÁRIO DE SALAS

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

# FORMULÁRIO DE RESERVAS
class ReservaForm(forms.Form):

    sala = forms.ModelChoiceField(
        queryset=Sala.objects.none(),
        label='Sala',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    data = forms.DateField(
        label='Data',
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )

    horarios = forms.MultipleChoiceField(
        choices=Reserva.HORARIOS_CHOICES,
        label='Horários',
        widget=forms.MultipleHiddenInput()
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        if not user or not user.is_authenticated:
            return

        perfil = getattr(user, 'perfil', None)

        if user.is_superuser or (perfil and perfil.tipo == 'ADM'):
            self.fields['sala'].queryset = Sala.objects.filter(ativa=True)

        elif perfil:
            self.fields['sala'].queryset = Sala.objects.filter(
                ativa=True
            ).filter(
                Q(restrita=False) |
                Q(autorizados=perfil)
            ).distinct()

    def clean(self):
        dados = super().clean()

        sala = dados.get('sala')
        data = dados.get('data')
        horarios = dados.get('horarios')

        if not self.user or not self.user.is_authenticated:
            raise ValidationError(
                'É necessário estar autenticado para realizar uma reserva.'
            )

        perfil = getattr(self.user, 'perfil', None)

        if not perfil and not self.user.is_superuser:
            raise ValidationError(
                'Seu usuário não possui um perfil cadastrado.'
            )

        if not sala or not data or not horarios:
            return dados

        # Verificar se não existem horários repetidos
        if len(horarios) != len(set(horarios)):
            self.add_error(
                'horarios',
                'Não selecione o mesmo horário mais de uma vez.'
            )
            return dados

        # Verificar o período permitido para reservas
        hoje = timezone.localdate()

        if data < hoje:
            self.add_error('data', 'Não é possível reservar em uma data passada.')
            return dados

        if data > hoje + datetime.timedelta(days=7):
            self.add_error(
                'data',
                'As reservas só podem ser feitas com até 7 dias de antecedência.'
            )
            return dados

        # Verificar autorização para sala restrita
        if (
            not self.user.is_superuser
            and sala.restrita
            and (not perfil or perfil.tipo != 'ADM')
            and not sala.autorizados.filter(pk=perfil.pk).exists()
        ):
            raise ValidationError(
                'Você não possui autorização para reservar esta sala.'
            )

        horarios_grade = [
            valor for valor, descricao in Reserva.HORARIOS_CHOICES
        ]

        indices_solicitados = {
            horarios_grade.index(horario)
            for horario in horarios
        }

        # Verificar se os horários escolhidos já passaram
        agora = timezone.localtime()

        if data == hoje:
            for horario in horarios:
                hora_reserva = datetime.datetime.strptime(
                    horario, '%H:%M'
                ).time()

                if hora_reserva <= agora.time():
                    self.add_error(
                        'horarios',
                        'Um ou mais horários escolhidos já passaram.'
                    )
                    break

        # Verificar horários já ocupados por outras reservas
        reservas_existentes = Reserva.objects.filter(
            sala=sala,
            data=data,
            cancelada=False
        )

        indices_ocupados = set()

        for reserva in reservas_existentes:
            if reserva.horario_inicio not in horarios_grade:
                continue

            indice_inicio = horarios_grade.index(reserva.horario_inicio)

            for indice in range(
                indice_inicio,
                indice_inicio + reserva.quantidade_horarios
            ):
                if indice < len(horarios_grade):
                    indices_ocupados.add(indice)

        if indices_solicitados & indices_ocupados:
            self.add_error(
                'horarios',
                'Um ou mais horários escolhidos já estão reservados nesta sala.'
            )

        return dados

    def save(self):
        sala = self.cleaned_data['sala']
        data = self.cleaned_data['data']
        horarios = self.cleaned_data['horarios']

        reservas_criadas = []

        for horario in horarios:
            reserva = Reserva.objects.create(
                sala=sala,
                usuario=self.user,
                data=data,
                horario_inicio=horario,
                quantidade_horarios=1
            )

            reservas_criadas.append(reserva)

        return reservas_criadas



# FORMULÁRIO DE CADASTRO DE USUÁRIOS
class UsuarioCadastroForm(UserCreationForm):

    matricula = forms.CharField(
        max_length=20,
        label='Matrícula',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    tipo = forms.ChoiceField(
        choices=PerfilUsuario.TIPO_USUARIO,
        label='Perfil',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    departamento = forms.CharField(
        max_length=100,
        required=False,
        label='Departamento',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
        ]

        labels = {
            'username': 'Nome de usuário',
            'first_name': 'Nome',
            'last_name': 'Sobrenome',
            'email': 'E-mail',
        }

        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula']

        if PerfilUsuario.objects.filter(matricula=matricula).exists():
            raise forms.ValidationError(
                'Esta matrícula já está cadastrada.'
            )

        return matricula

    def save(self, commit=True):
        usuario = super().save(commit=commit)

        if commit:
            PerfilUsuario.objects.create(
                user=usuario,
                matricula=self.cleaned_data['matricula'],
                tipo=self.cleaned_data['tipo'],
                departamento=self.cleaned_data['departamento']
            )

        return usuario


# FORMULÁRIO DE EDIÇÃO DE USUÁRIOS
class UsuarioEdicaoForm(forms.ModelForm):

    matricula = forms.CharField(
        max_length=20,
        label='Matrícula',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    tipo = forms.ChoiceField(
        choices=PerfilUsuario.TIPO_USUARIO,
        label='Perfil',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    departamento = forms.CharField(
        max_length=100,
        required=False,
        label='Departamento',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    nova_senha = forms.CharField(
        required=False,
        label='Nova senha',
        help_text='Deixe vazio para manter a senha atual.',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Digite a nova senha'
        })
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
        ]

        labels = {
            'username': 'Nome de usuário',
            'first_name': 'Nome',
            'last_name': 'Sobrenome',
            'email': 'E-mail',
        }

        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, pode_alterar_senha=False, **kwargs):
        super().__init__(*args, **kwargs)

        self.perfil = self.instance.perfil

        self.fields['matricula'].initial = self.perfil.matricula
        self.fields['tipo'].initial = self.perfil.tipo
        self.fields['departamento'].initial = self.perfil.departamento

        if not pode_alterar_senha:
            self.fields.pop('nova_senha')

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula']

        existe = PerfilUsuario.objects.filter(
            matricula=matricula
        ).exclude(pk=self.perfil.pk).exists()

        if existe:
            raise forms.ValidationError(
                'Esta matrícula já está cadastrada.'
            )

        return matricula

    def clean_nova_senha(self):
        senha = self.cleaned_data.get('nova_senha')

        if senha:
            try:
                validate_password(senha, self.instance)
            except ValidationError as erro:
                raise forms.ValidationError(erro.messages)

        return senha

    def save(self, commit=True):
        usuario = super().save(commit=False)

        nova_senha = self.cleaned_data.get('nova_senha')

        if nova_senha:
            usuario.set_password(nova_senha)

        if commit:
            usuario.save()

        self.perfil.matricula = self.cleaned_data['matricula']
        self.perfil.tipo = self.cleaned_data['tipo']
        self.perfil.departamento = self.cleaned_data['departamento']

        if commit:
            self.perfil.save()

        return usuario
