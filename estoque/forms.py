
from django import forms
from .models import Medicamento, Lote


class MedicamentoForm(forms.ModelForm):

    class Meta:
        model = Medicamento
        fields = [
            'nome',
            'principio_ativo',
            'concentracao',
            'forma_farmaceutica',
            'volume',
            'apresentacao',
            'indicacao',
            'descricao',
            'bula_texto',
            'imagem',
            'bula_pdf',
            'estoque_minimo',
        ]

        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Nome do medicamento'}),
            'principio_ativo': forms.TextInput(attrs={'placeholder': 'Princípio ativo'}),
            'concentracao': forms.TextInput(attrs={'placeholder': 'Ex.: 500 mg'}),
            'forma_farmaceutica': forms.TextInput(attrs={'placeholder': 'Ex.: Comprimido, xarope'}),
            'volume': forms.TextInput(attrs={'placeholder': 'Ex.: 100 ml'}),
            'apresentacao': forms.TextInput(attrs={'placeholder': 'Ex.: Caixa com 20 comprimidos'}),
            'indicacao': forms.Textarea(attrs={'rows': 3}),
            'descricao': forms.Textarea(attrs={'rows': 3}),
            'bula_texto': forms.Textarea(attrs={'rows': 8}),
        }


class LoteForm(forms.ModelForm):

    def clean(self):
        cleaned_data = super().clean()

        # Valida a relação cronológica entre fabricação, validade e data atual.
        fabricacao = cleaned_data.get('data_fabricacao')
        validade = cleaned_data.get('data_validade')

        if fabricacao and validade:
            if fabricacao > validade:
                self.add_error(
                    'data_validade',
                    'A validade não pode ser anterior à fabricação.'
                )

        if fabricacao:
            from django.utils import timezone

            if fabricacao > timezone.localdate():
                self.add_error(
                    'data_fabricacao',
                    'A data de fabricação não pode estar no futuro.'
                )

        return cleaned_data

    class Meta:
        model = Lote
        fields = [
            'medicamento',
            'numero_lote',
            'quantidade',
            'data_fabricacao',
            'data_validade',
        ]

        widgets = {
            'medicamento': forms.Select(),

            'numero_lote': forms.TextInput(
                attrs={'placeholder': 'Ex.: DIP001'}
            ),

            'quantidade': forms.NumberInput(
                attrs={
                    'min': 1,
                    'placeholder': 'Quantidade recebida'
                }
            ),

            'data_fabricacao': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'data_validade': forms.DateInput(
                attrs={'type': 'date'}
            ),
        }