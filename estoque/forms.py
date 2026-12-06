
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.validators import MinValueValidator
from django.utils import timezone
from .models import Medicamento, Lote, Movimentacao


class FormularioAcessivelMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._atualizar_atributos_acessiveis()

    def is_valid(self):
        valido = super().is_valid()
        self._atualizar_atributos_acessiveis()
        return valido

    def _atualizar_atributos_acessiveis(self):
        erros = self._errors or {}
        for nome, campo in self.fields.items():
            identificador = campo.widget.attrs.setdefault('id', f'id_{nome}')
            descricoes = []
            if campo.help_text:
                descricoes.append(f'{identificador}-ajuda')
            if erros.get(nome):
                descricoes.append(f'{identificador}-erro')
                campo.widget.attrs['aria-invalid'] = 'true'
            else:
                campo.widget.attrs['aria-invalid'] = 'false'
            if descricoes:
                campo.widget.attrs['aria-describedby'] = ' '.join(descricoes)
            else:
                campo.widget.attrs.pop('aria-describedby', None)


class LoginFarmedicForm(FormularioAcessivelMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'autocomplete': 'username',
            'required': True,
        })
        self.fields['password'].widget.attrs.update({
            'autocomplete': 'current-password',
            'required': True,
        })


class LoteComSaldoSelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs
        )
        lote_id = str(value)
        if lote_id in self.saldos:
            saldo, validade = self.saldos[lote_id]
            option['attrs']['data-saldo'] = saldo
            option['attrs']['data-validade'] = validade
        return option


class MedicamentoForm(FormularioAcessivelMixin, forms.ModelForm):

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
        labels = {
            'nome': 'Nome do medicamento',
            'principio_ativo': 'Princípio ativo',
            'concentracao': 'Concentração',
            'forma_farmaceutica': 'Forma farmacêutica',
            'volume': 'Volume',
            'apresentacao': 'Apresentação',
            'indicacao': 'Indicação',
            'descricao': 'Descrição',
            'bula_texto': 'Texto da bula',
            'imagem': 'Imagem do medicamento',
            'bula_pdf': 'Arquivo da bula em PDF',
            'estoque_minimo': 'Estoque mínimo',
        }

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


class LoteForm(FormularioAcessivelMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data_fabricacao'].widget.attrs['max'] = timezone.localdate().isoformat()
        self.fields['medicamento'].empty_label = 'Selecione um medicamento'
        if 'quantidade' in self.fields:
            self.fields['quantidade'].min_value = 1
            self.fields['quantidade'].validators.append(MinValueValidator(1))
            self.fields['quantidade'].widget.attrs.update({'min': 1, 'step': 1})
        if self.instance and self.instance.pk:
            self.fields.pop('quantidade')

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
        labels = {
            'medicamento': 'Medicamento',
            'numero_lote': 'Número do lote',
            'quantidade': 'Quantidade inicial',
            'data_fabricacao': 'Data de fabricação',
            'data_validade': 'Data de validade',
        }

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


class MovimentacaoForm(FormularioAcessivelMixin, forms.ModelForm):
    class Meta:
        model = Movimentacao
        fields = ['lote', 'tipo', 'quantidade', 'observacao']
        labels = {
            'lote': 'Lote',
            'tipo': 'Tipo da movimentação',
            'quantidade': 'Quantidade',
            'observacao': 'Observação',
        }
        widgets = {
            'quantidade': forms.NumberInput(attrs={'min': 1, 'step': 1}),
            'observacao': forms.TextInput(attrs={'maxlength': 255}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        lotes = Lote.objects.select_related('medicamento').order_by(
            'medicamento__nome', 'data_validade', 'numero_lote'
        )
        self.fields['lote'].queryset = lotes
        self.fields['lote'].empty_label = 'Selecione um lote'
        self.fields['lote'].widget = LoteComSaldoSelect(choices=self.fields['lote'].choices)
        self.fields['lote'].widget.saldos = {
            str(lote.pk): (lote.quantidade, lote.data_validade.isoformat())
            for lote in lotes
        }
        self.fields['lote'].label_from_instance = lambda lote: (
            f'{lote.medicamento.nome} - {lote.numero_lote} - '
            f'validade: {lote.data_validade:%d/%m/%Y} - saldo: {lote.quantidade}'
        )
        self.fields['tipo'].choices = Movimentacao.Tipo.choices


class FiltroMovimentacaoForm(FormularioAcessivelMixin, forms.Form):
    medicamento = forms.ModelChoiceField(
        label='Medicamento',
        queryset=Medicamento.objects.all().order_by('nome'),
        required=False,
        empty_label='Todos os medicamentos',
    )
    tipo = forms.ChoiceField(
        label='Tipo da movimentação',
        required=False,
        choices=(('', 'Todos os tipos'), *Movimentacao.Tipo.choices),
    )
    data_inicial = forms.DateField(
        required=False,
        label='Data inicial',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    data_final = forms.DateField(
        required=False,
        label='Data final',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    def clean(self):
        cleaned_data = super().clean()
        data_inicial = cleaned_data.get('data_inicial')
        data_final = cleaned_data.get('data_final')
        if data_inicial and data_final and data_inicial > data_final:
            self.add_error('data_final', 'A data final deve ser igual ou posterior à inicial.')
        return cleaned_data