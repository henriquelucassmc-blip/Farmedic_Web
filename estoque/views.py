
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, OuterRef, Q, Subquery, Sum
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_POST
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from .models import Medicamento, Lote, Movimentacao
from .forms import (
    FiltroMovimentacaoForm,
    LoteForm,
    MedicamentoForm,
    MovimentacaoForm,
)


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

    medicamentos_reposicao = list(
        Medicamento.objects.filter(ativo=True, estoque_minimo__gt=0)
        .annotate(
            saldo_disponivel=Sum(
                'lotes__quantidade',
                filter=Q(lotes__data_validade__gte=hoje),
                default=0,
            )
        )
        .filter(saldo_disponivel__lt=F('estoque_minimo'))
        .order_by('nome')
    )
    for medicamento in medicamentos_reposicao:
        medicamento.quantidade_faltante = (
            medicamento.estoque_minimo - medicamento.saldo_disponivel
        )

    return render(request, 'estoque/dashboard.html', {
        'medicamentos_alerta': medicamentos_alerta,
        'lotes_alerta': lotes_alerta,
        'medicamentos_reposicao': medicamentos_reposicao,
    })


@login_required
def estoque(request):
    hoje = timezone.localdate()
    medicamentos = Medicamento.objects.filter(ativo=True).annotate(
        saldo_disponivel=Sum(
            'lotes__quantidade',
            filter=Q(lotes__data_validade__gte=hoje),
            default=0,
        )
    )

    return render(request, 'estoque/estoque.html', {
        'medicamentos': medicamentos
    })


@login_required
def detalhe_medicamento(request, id):
    hoje = timezone.localdate()
    medicamento = get_object_or_404(
        Medicamento.objects.annotate(
            saldo_disponivel=Sum(
                'lotes__quantidade',
                filter=Q(lotes__data_validade__gte=hoje),
                default=0,
            )
        ),
        pk=id,
    )
    lotes = list(medicamento.lotes.order_by('data_validade', 'numero_lote'))

    for lote in lotes:
        lote.tempo_validade = calcular_tempo_validade(lote.data_validade)
        lote.status_validade = (
            'expired' if lote.data_validade < hoje
            else 'today' if lote.data_validade == hoje
            else 'available'
        )

    return render(request, 'estoque/detalhe_medicamento.html', {
        'medicamento': medicamento,
        'lotes': lotes,
        'hoje': hoje,
    })


@login_required
@permission_required('estoque.add_medicamento', raise_exception=True)
def cadastrar_medicamento(request):
    if request.method == 'POST':
        form = MedicamentoForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(request, 'Medicamento cadastrado com sucesso.')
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
            with transaction.atomic():
                lote = form.save()
                Movimentacao.objects.create(
                    lote=lote,
                    tipo=Movimentacao.Tipo.ENTRADA,
                    quantidade=lote.quantidade,
                    usuario=request.user,
                    observacao='Entrada inicial do lote',
                )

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
    try:
        lote.delete()
        messages.success(request, 'Lote excluído com sucesso.')
    except ProtectedError:
        messages.error(
            request,
            'Não é possível remover este lote porque há movimentações vinculadas; o histórico foi preservado.',
        )
    return redirect('listar_lotes')


@login_required
@permission_required('estoque.add_movimentacao', raise_exception=True)
def registrar_movimentacao(request):
    form = MovimentacaoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        dados = form.cleaned_data
        with transaction.atomic():
            lote = Lote.objects.select_for_update().select_related(
                'medicamento'
            ).get(pk=dados['lote'].pk)
            hoje = timezone.localdate()

            if lote.data_validade < hoje:
                form.add_error(
                    'lote',
                    'Não é possível registrar entradas nem saídas em um lote vencido.',
                )
            elif (
                dados['tipo'] == Movimentacao.Tipo.SAIDA
                and dados['quantidade'] > lote.quantidade
            ):
                form.add_error(
                    'quantidade',
                    f'A saída solicitada excede o saldo atual de {lote.quantidade}.',
                )
            else:
                if dados['tipo'] == Movimentacao.Tipo.ENTRADA:
                    lote.quantidade += dados['quantidade']
                else:
                    lote.quantidade -= dados['quantidade']
                lote.save(update_fields=['quantidade'])
                Movimentacao.objects.create(
                    lote=lote,
                    tipo=dados['tipo'],
                    quantidade=dados['quantidade'],
                    usuario=request.user,
                    observacao=dados['observacao'],
                )
                messages.success(request, 'Movimentação registrada com sucesso.')
                return redirect('relatorio_movimentacoes')

    return render(request, 'estoque/registrar_movimentacao.html', {
        'form': form,
    })


@login_required
def relatorio_movimentacoes(request):
    form = FiltroMovimentacaoForm(request.GET or None)
    movimentacoes = Movimentacao.objects.select_related(
        'lote__medicamento', 'usuario'
    )
    if form.is_valid():
        dados = form.cleaned_data
        if dados['medicamento']:
            movimentacoes = movimentacoes.filter(
                lote__medicamento=dados['medicamento']
            )
        if dados['tipo']:
            movimentacoes = movimentacoes.filter(tipo=dados['tipo'])
        if dados['data_inicial']:
            movimentacoes = movimentacoes.filter(
                data_hora__date__gte=dados['data_inicial']
            )
        if dados['data_final']:
            movimentacoes = movimentacoes.filter(
                data_hora__date__lte=dados['data_final']
            )

    total_entradas = movimentacoes.filter(
        tipo=Movimentacao.Tipo.ENTRADA
    ).aggregate(total=Sum('quantidade'))['total'] or 0
    total_saidas = movimentacoes.filter(
        tipo=Movimentacao.Tipo.SAIDA
    ).aggregate(total=Sum('quantidade'))['total'] or 0
    pagina = Paginator(movimentacoes, 20).get_page(request.GET.get('pagina'))
    return render(request, 'estoque/relatorio_movimentacoes.html', {
        'form': form,
        'pagina': pagina,
        'total_entradas': total_entradas,
        'total_saidas': total_saidas,
    })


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