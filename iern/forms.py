from django import forms
from .models import Direcao


class DirecaoForm(forms.ModelForm):

    class Meta:
        model = Direcao

        fields = (
            # Dados Pessoais
            'nome',
            'telefone',
            'cpf',
            'data_de_nascimento',
            'email',
            'endereco',

            # Dados Profissionais
            'cargo',
            'setor',
            'data_ingresso',
            'situacao',
        )

        widgets = {
            'data_de_nascimento': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),

            'data_ingresso': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),

            'nome': forms.TextInput(attrs={
                'class': 'form-control'
            }),

            'telefone': forms.TextInput(attrs={
                'class': 'form-control'
            }),

            'cpf': forms.TextInput(attrs={
                'class': 'form-control'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control'
            }),

            'endereco': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2
            }),

            'cargo': forms.TextInput(attrs={
                'class': 'form-control'
            }),

            'setor': forms.TextInput(attrs={
                'class': 'form-control'
            }),

            'situacao': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
