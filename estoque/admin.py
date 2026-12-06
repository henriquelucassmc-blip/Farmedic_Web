from django.contrib import admin
from .models import Medicamento, Lote, Movimentacao


@admin.register(Medicamento)
class MedicamentoAdmin(admin.ModelAdmin):
    list_display = (
        'nome',
        'principio_ativo',
        'concentracao',
        'forma_farmaceutica'
    )

    search_fields = ('nome', 'principio_ativo')


@admin.register(Lote)
class LoteAdmin(admin.ModelAdmin):
    list_display = (
        'medicamento',
        'numero_lote',
        'quantidade',
        'data_validade'
    )

    search_fields = ('numero_lote',)
    list_filter = ('data_validade',)


@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ('data_hora', 'lote', 'tipo', 'quantidade', 'usuario')
    list_filter = ('tipo', 'data_hora')
    search_fields = ('lote__numero_lote', 'lote__medicamento__nome')