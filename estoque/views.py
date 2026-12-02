
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import OuterRef, Subquery
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_POST
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from .models import Medicamento, Lote
from .forms import MedicamentoForm, LoteForm


def calcular_tempo_validade(data_validade):
    hoje = timezone.localdate()

    # relativedelta mantém a contagem em meses e anos sem aproximar por dias.
    if data_validade < hoje:
        diferenca = relativedelta(hoje, data_validade)

        partes = []

        if diferenca.years:
            partes.append(
                f"{diferenca.years} {'ano' if diferenca.years == 1 else 'anos'}"
            )

        if diferenca.months:
            partes.append(
                f"{diferenca.months} {'mês' if diferenca.months == 1 else 'meses'}"
            )

        if diferenca.days:
            partes.append(
                f"{diferenca.days} {'dia' if diferenca.days == 1 else 'dias'}"
            )

        return 'Vencido há ' + ' e '.join(partes)

    if data_validade == hoje:
        return 'Vence hoje'

    diferenca = relativedelta(data_validade, hoje)

    if diferenca.years or diferenca.months >= 2:
        partes = []

        if diferenca.years:
            partes.append(
                f"{diferenca.years} {'ano' if diferenca.years == 1 else 'anos'}"
            )

        if diferenca.months:
            partes.append(
                f"{diferenca.months} {'mês' if diferenca.months == 1 else 'meses'}"
            )

        return 'Vence em ' + ' e '.join(partes)

    if diferenca.months == 1:
        return 'Vence em 1 mês'

    return f'Vence em {diferenca.days} dias'


@login_required
def dashboard(request):
    hoje = timezone.localdate()
    # O painel prioriza os vencimentos mais próximos e não mistura inativos.
    lotes_ativos = Lote.objects.filter(
        medicamento__ativo=True
    ).select_related('medicamento').order_by('data_validade', 'pk')

    lotes_alerta = list(lotes_ativos[:10])
    for lote in lotes_alerta:
        lote.tempo_validade = calcular_tempo_validade(lote.data_validade)
        lote.status_validade = (
            'expired' if lote.data_validade < hoje
            else 'today' if lote.data_validade == hoje
            else 'upcoming'
        )

    # A subconsulta escolhe um único lote mais próximo para cada medicamento.
    proximo_lote = Lote.objects.filter(
        medicamento_id=OuterRef('pk')
    ).order_by('data_validade', 'pk')
    medicamentos_alerta = list(
        Medicamento.objects.filter(
            ativo=True,
            pk__in=Lote.objects.filter(
                medicamento__ativo=True
            ).values('medicamento_id')
        )
        .annotate(
            validade_alerta=Subquery(
                proximo_lote.values('data_validade')[:1]
            ),
            numero_lote_alerta=Subquery(
                proximo_lote.values('numero_lote')[:1]
            ),
        )
        .order_by('validade_alerta', 'pk')[:10]
    )
    for medicamento in medicamentos_alerta:
        medicamento.tempo_validade = calcular_tempo_validade(
            medicamento.validade_alerta
        )
        medicamento.status_validade = (
            'expired' if medicamento.validade_alerta < hoje
            else 'today' if medicamento.validade_alerta == hoje
            else 'upcoming'
        )

    return render(request, 'estoque/dashboard.html', {
        'medicamentos_alerta': medicamentos_alerta,
        'lotes_alerta': lotes_alerta,
    })


@login_required
def estoque(request):
    medicamentos = Medicamento.objects.filter(ativo=True)

    return render(request, 'estoque/estoque.html', {
        'medicamentos': medicamentos
    })


@login_required
@permission_required('estoque.add_medicamento', raise_exception=True)
def cadastrar_medicamento(request):
    if request.method == 'POST':
        form = MedicamentoForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect('estoque')

    else:
        form = MedicamentoForm()

    return render(request, 'estoque/cadastrar_medicamento.html', {
        'form': form
    })


@login_required
@permission_required('estoque.change_medicamento', raise_exception=True)
def editar_medicamento(request, id):
    medicamento = get_object_or_404(Medicamento, id=id)

    if request.method == 'POST':
        form = MedicamentoForm(
            request.POST,
            request.FILES,
            instance=medicamento
        )

        if form.is_valid():
            form.save()
            messages.success(request, 'Medicamento atualizado com sucesso.')
            return redirect('estoque')

    else:
        form = MedicamentoForm(instance=medicamento)

    return render(request, 'estoque/editar_medicamento.html', {
        'form': form,
        'medicamento': medicamento
    })


@login_required
@permission_required('estoque.change_medicamento', raise_exception=True)
@require_POST
def inativar_medicamento(request, id):
    medicamento = get_object_or_404(Medicamento, id=id)
    medicamento.ativo = False
    medicamento.save()

    messages.success(
        request,
        'Medicamento inativado com sucesso.'
    )

    return redirect('estoque')



@login_required
@permission_required('estoque.delete_medicamento', raise_exception=True)
@require_POST
def excluir_medicamento(request, id):
    medicamento = get_object_or_404(Medicamento, id=id)

    estava_inativo = not medicamento.ativo

    try:
        medicamento.delete()

        messages.success(
            request,
            'Medicamento excluído permanentemente.'
        )

    except ProtectedError:
        # Lotes vinculados preservam o histórico e impedem a exclusão definitiva.
        messages.error(
            request,
            'Não é possível excluir este medicamento porque existem lotes vinculados.'
        )

    if estava_inativo:
        return redirect('medicamentos_inativos')

    return redirect('estoque')


@login_required
def medicamentos_inativos(request):
    medicamentos = Medicamento.objects.filter(ativo=False)

    return render(request, 'estoque/medicamentos_inativos.html', {
        'medicamentos': medicamentos
    })


@login_required
@permission_required('estoque.change_medicamento', raise_exception=True)
@require_POST
def reativar_medicamento(request, id):
    medicamento = get_object_or_404(Medicamento, id=id)

    medicamento.ativo = True
    medicamento.save()

    messages.success(
        request,
        f'{medicamento.nome} foi reativado com sucesso.'
    )

    return redirect('medicamentos_inativos')



@login_required
@permission_required('estoque.add_lote', raise_exception=True)
def cadastrar_lote(request):

    if request.method == 'POST':
        form = LoteForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Lote cadastrado com sucesso.'
            )

            return redirect('cadastrar_lote')

    else:
        form = LoteForm()

    return render(request, 'estoque/cadastrar_lote.html', {
        'form': form
    })


@login_required
@permission_required('estoque.change_lote', raise_exception=True)
def editar_lote(request, id):
    lote = get_object_or_404(Lote, id=id)

    if request.method == 'POST':
        form = LoteForm(request.POST, instance=lote)

        if form.is_valid():
            form.save()
            messages.success(request, 'Lote atualizado com sucesso.')
            return redirect('listar_lotes')

    else:
        form = LoteForm(instance=lote)

    return render(request, 'estoque/cadastrar_lote.html', {
        'form': form,
        'lote': lote,
    })


@login_required
@permission_required('estoque.delete_lote', raise_exception=True)
@require_POST
def excluir_lote(request, id):
    lote = get_object_or_404(Lote, id=id)
    lote.delete()
    messages.success(request, 'Lote excluído com sucesso.')
    return redirect('listar_lotes')


@login_required
def listar_lotes(request):
    lotes = list(
        Lote.objects.select_related(
            'medicamento'
        ).order_by('data_validade')
    )

    for lote in lotes:
        lote.tempo_validade = calcular_tempo_validade(
            lote.data_validade
        )

    return render(request, 'estoque/lotes.html', {
        'lotes': lotes
    })