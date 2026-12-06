
from django.urls import path
from . import views

urlpatterns = [
path('menu/', views.dashboard, name='dashboard'),
path('estoque/', views.estoque, name='estoque'),
path('estoque/medicamento/<int:id>/', views.detalhe_medicamento, name='detalhe_medicamento'),
path('estoque/cadastrar/', views.cadastrar_medicamento, name='cadastrar_medicamento'),
path('estoque/editar/<int:id>/', views.editar_medicamento, name='editar_medicamento'),
path('estoque/inativar/<int:id>/', views.inativar_medicamento, name='inativar_medicamento'),
path('estoque/excluir/<int:id>/', views.excluir_medicamento ,name='excluir_medicamento'),
path('estoque/inativos/', views.medicamentos_inativos, name='medicamentos_inativos'),
path('estoque/reativar/<int:id>/', views.reativar_medicamento, name='reativar_medicamento'),
path('estoque/lotes/cadastrar/', views.cadastrar_lote, name='cadastrar_lote'),
path('estoque/lotes/editar/<int:id>/', views.editar_lote, name='editar_lote'),
path('estoque/lotes/excluir/<int:id>/', views.excluir_lote, name='excluir_lote'),
path('estoque/lotes/', views.listar_lotes, name='listar_lotes'),
path('movimentacoes/registrar/', views.registrar_movimentacao, name='registrar_movimentacao'),
path('movimentacoes/', views.relatorio_movimentacoes, name='relatorio_movimentacoes'),
]
