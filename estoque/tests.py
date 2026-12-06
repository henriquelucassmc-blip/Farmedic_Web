import re
from datetime import date, datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Lote, Medicamento, Movimentacao
from .views import calcular_tempo_validade


class AuthenticationAccessTests(TestCase):
	def test_login_brand_link_stays_on_login_page(self):
		response = self.client.get('/')

		self.assertContains(
			response,
			'<a class="brand-logo" href="/"',
		)

	def test_anonymous_user_is_redirected_from_dashboard_to_login(self):
		response = self.client.get(reverse('dashboard'))

		self.assertRedirects(response, '/?next=/menu/')

	def test_root_displays_login_page(self):
		response = self.client.get('/')

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Acesse sua conta')

	def test_dashboard_is_available_at_menu_path(self):
		self.assertEqual(reverse('dashboard'), '/menu/')

	def test_authenticated_header_has_post_logout_button_but_login_does_not(self):
		user_model = get_user_model()
		user = user_model.objects.create_user(
			username='header-user',
			password='test-password',
		)
		self.client.force_login(user)

		response = self.client.get(reverse('dashboard'))

		self.assertContains(response, 'action="/logout/"')
		self.assertContains(response, 'class="logout-button"')
		self.assertContains(response, 'type="submit">Sair</button>')

		self.client.logout()
		login_response = self.client.get('/')
		self.assertNotContains(login_response, 'logout-button')


class DashboardExpiryAlertTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='dashboard-user',
			password='test-password',
		)
		self.client.force_login(self.user)

	def test_dashboard_limits_expiry_sections_and_uses_unique_medicines(self):
		today = timezone.localdate()
		medicamentos = [
			Medicamento.objects.create(
				nome=f'Medicamento {index}',
				principio_ativo='Ativo de teste',
				concentracao='100 mg',
				forma_farmaceutica='Comprimido',
			)
			for index in range(12)
		]

		for index, medicamento in enumerate(medicamentos):
			for lote_index in range(2 if index == 0 else 1):
				data_validade = (
					today - timedelta(days=1)
					if index == 0 and lote_index == 0
					else today + timedelta(days=index + lote_index)
				)
				Lote.objects.create(
					medicamento=medicamento,
					numero_lote=f'LOTE-{index}-{lote_index}',
					quantidade=10,
					data_fabricacao=today - timedelta(days=30),
					data_validade=data_validade,
				)

		response = self.client.get(reverse('dashboard'))

		self.assertEqual(response.status_code, 200)
		medicamentos_alerta = response.context['medicamentos_alerta']
		lotes_alerta = response.context['lotes_alerta']
		self.assertEqual(len(medicamentos_alerta), 10)
		self.assertEqual(
			len({medicamento.pk for medicamento in medicamentos_alerta}),
			10,
		)
		self.assertEqual(len(lotes_alerta), 10)
		self.assertEqual(medicamentos_alerta[0].status_validade, 'expired')
		self.assertEqual(lotes_alerta[0].status_validade, 'expired')
		self.assertContains(response, 'Medicamentos vencidos ou a vencer')
		self.assertContains(response, 'Lotes vencidos ou a vencer')


class InventorySearchTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='inventory-user',
			password='test-password',
		)
		self.client.force_login(self.user)
		self.medicamento = Medicamento.objects.create(
			nome='Ácido de teste',
			principio_ativo='Composto ativo',
			concentracao='500 mg',
			forma_farmaceutica='Comprimido',
		)

	def test_inventory_page_renders_searchable_medicine_card(self):
		response = self.client.get(reverse('estoque'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'id="buscar-medicamento"')
		self.assertContains(response, 'data-medicine-card')
		self.assertContains(
			response,
			'Ácido de teste Composto ativo 500 mg Comprimido',
		)
		self.assertContains(response, 'estoque/js/estoque.js')

	def test_inventory_card_links_to_medicine_details(self):
		response = self.client.get(reverse('estoque'))

		self.assertContains(
			response,
			f'href="{reverse("detalhe_medicamento", args=[self.medicamento.id])}"',
		)

	def test_medicine_details_show_product_and_valid_stock_without_price(self):
		today = timezone.localdate()
		self.medicamento.apresentacao = 'Caixa com 20 comprimidos'
		self.medicamento.indicacao = 'Indicação de teste'
		self.medicamento.descricao = 'Descrição completa de teste'
		self.medicamento.bula_texto = 'Informações da bula'
		self.medicamento.save()
		Lote.objects.create(
			medicamento=self.medicamento,
			numero_lote='LOTE-VALIDO',
			quantidade=8,
			data_fabricacao=today - timedelta(days=30),
			data_validade=today + timedelta(days=90),
		)
		Lote.objects.create(
			medicamento=self.medicamento,
			numero_lote='LOTE-VENCIDO',
			quantidade=5,
			data_fabricacao=today - timedelta(days=400),
			data_validade=today - timedelta(days=1),
		)

		response = self.client.get(
			reverse('detalhe_medicamento', args=[self.medicamento.id])
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['medicamento'].saldo_disponivel, 8)
		self.assertContains(response, 'Caixa com 20 comprimidos')
		self.assertContains(response, 'Indicação de teste')
		self.assertContains(response, 'Descrição completa de teste')
		self.assertContains(response, 'Informações da bula')
		self.assertContains(response, 'LOTE-VALIDO')
		self.assertContains(response, 'LOTE-VENCIDO')
		self.assertNotContains(response, 'R$')


class EditarLoteTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='editor',
			password='test-password',
		)
		permission = Permission.objects.get(
			content_type__app_label='estoque',
			codename='change_lote',
		)
		self.user.user_permissions.add(permission)
		self.client.force_login(self.user)

		self.medicamento = Medicamento.objects.create(
			nome='Medicamento de teste',
			principio_ativo='Ativo de teste',
			concentracao='100 mg',
			forma_farmaceutica='Comprimido',
		)
		self.lote = Lote.objects.create(
			medicamento=self.medicamento,
			numero_lote='LOTE-001',
			quantidade=10,
			data_fabricacao=date(2020, 1, 1),
			data_validade=date(2030, 1, 1),
		)

	def test_get_shows_existing_lote_values(self):
		response = self.client.get(
			reverse('editar_lote', args=[self.lote.id])
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'LOTE-001')
		self.assertNotContains(response, 'name="quantidade"')

	def test_post_updates_lote_and_redirects_to_list(self):
		response = self.client.post(
			reverse('editar_lote', args=[self.lote.id]),
			{
				'medicamento': self.medicamento.id,
				'numero_lote': 'LOTE-002',
				'quantidade': 25,
				'data_fabricacao': '2020-01-01',
				'data_validade': '2031-01-01',
			},
		)

		self.assertRedirects(response, reverse('listar_lotes'))
		self.lote.refresh_from_db()
		self.assertEqual(self.lote.numero_lote, 'LOTE-002')
		self.assertEqual(self.lote.quantidade, 10)

	def test_future_manufacturing_date_does_not_update_lote(self):
		tomorrow = timezone.localdate() + timedelta(days=1)
		response = self.client.post(
			reverse('editar_lote', args=[self.lote.id]),
			{
				'medicamento': self.medicamento.id,
				'numero_lote': 'LOTE-INVALIDO',
				'quantidade': 25,
				'data_fabricacao': tomorrow.isoformat(),
				'data_validade': (tomorrow + timedelta(days=10)).isoformat(),
			},
		)

		self.assertEqual(response.status_code, 200)
		self.assertIn('data_fabricacao', response.context['form'].errors)
		self.lote.refresh_from_db()
		self.assertEqual(self.lote.numero_lote, 'LOTE-001')


class ExcluirLoteTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='lote-admin',
			password='test-password',
		)
		permission = Permission.objects.get(
			content_type__app_label='estoque',
			codename='delete_lote',
		)
		self.user.user_permissions.add(permission)
		self.client.force_login(self.user)

		self.medicamento = Medicamento.objects.create(
			nome='Medicamento para exclusão',
			principio_ativo='Ativo de teste',
			concentracao='100 mg',
			forma_farmaceutica='Comprimido',
		)
		self.lote = Lote.objects.create(
			medicamento=self.medicamento,
			numero_lote='LOTE-DELETE',
			quantidade=10,
			data_fabricacao=date(2020, 1, 1),
			data_validade=date(2030, 1, 1),
		)

	def test_delete_lote_requires_post(self):
		response = self.client.get(
			reverse('excluir_lote', args=[self.lote.id])
		)

		self.assertEqual(response.status_code, 405)
		self.assertTrue(Lote.objects.filter(pk=self.lote.pk).exists())

	def test_post_deletes_lote_and_redirects_to_list(self):
		response = self.client.post(
			reverse('excluir_lote', args=[self.lote.id])
		)

		self.assertRedirects(response, reverse('listar_lotes'))
		self.assertFalse(Lote.objects.filter(pk=self.lote.pk).exists())

	def test_delete_lote_requires_delete_permission(self):
		self.user.user_permissions.clear()
		response = self.client.post(
			reverse('excluir_lote', args=[self.lote.id])
		)

		self.assertEqual(response.status_code, 403)
		self.assertTrue(Lote.objects.filter(pk=self.lote.pk).exists())


class MovimentacaoTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='operador',
			password='test-password',
		)
		permission = Permission.objects.get(
			content_type__app_label='estoque',
			codename='add_movimentacao',
		)
		self.user.user_permissions.add(permission)
		self.client.force_login(self.user)
		self.medicamento = Medicamento.objects.create(
			nome='Medicamento movimentado',
			principio_ativo='Ativo de teste',
			concentracao='100 mg',
			forma_farmaceutica='Comprimido',
		)
		hoje = timezone.localdate()
		self.lote = Lote.objects.create(
			medicamento=self.medicamento,
			numero_lote='MOV-001',
			quantidade=10,
			data_fabricacao=hoje - timedelta(days=30),
			data_validade=hoje + timedelta(days=90),
		)

	def enviar_movimentacao(self, tipo, quantidade):
		return self.client.post(
			reverse('registrar_movimentacao'),
			{
				'lote': self.lote.pk,
				'tipo': tipo,
				'quantidade': quantidade,
				'observacao': '',
			},
		)

	def test_entrada_aumenta_saldo_e_registra_historico(self):
		response = self.enviar_movimentacao('entrada', 4)

		self.assertRedirects(response, reverse('relatorio_movimentacoes'))
		self.lote.refresh_from_db()
		self.assertEqual(self.lote.quantidade, 14)
		self.assertEqual(Movimentacao.objects.get().quantidade, 4)

	def test_saida_diminui_saldo_e_registra_historico(self):
		response = self.enviar_movimentacao('saida', 3)

		self.assertRedirects(response, reverse('relatorio_movimentacoes'))
		self.lote.refresh_from_db()
		self.assertEqual(self.lote.quantidade, 7)
		self.assertEqual(Movimentacao.objects.get().tipo, Movimentacao.Tipo.SAIDA)

	def test_saida_maior_que_saldo_e_rejeitada_sem_alteracoes(self):
		response = self.enviar_movimentacao('saida', 11)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'excede o saldo atual de 10')
		self.lote.refresh_from_db()
		self.assertEqual(self.lote.quantidade, 10)
		self.assertFalse(Movimentacao.objects.exists())

	def test_lote_vencido_rejeita_entrada_e_saida(self):
		self.lote.data_validade = timezone.localdate() - timedelta(days=1)
		self.lote.save(update_fields=['data_validade'])

		for tipo in ('entrada', 'saida'):
			with self.subTest(tipo=tipo):
				response = self.enviar_movimentacao(tipo, 1)
				self.assertEqual(response.status_code, 200)
				self.assertContains(response, 'entradas nem saídas em um lote vencido')

		self.lote.refresh_from_db()
		self.assertEqual(self.lote.quantidade, 10)
		self.assertFalse(Movimentacao.objects.exists())

	def test_registrar_movimentacao_exige_login_e_permissao(self):
		self.client.logout()
		resposta_anonima = self.client.post(reverse('registrar_movimentacao'))
		self.assertRedirects(
			resposta_anonima,
			f'/?next={reverse("registrar_movimentacao")}',
		)

		self.client.force_login(self.user)
		self.user.user_permissions.clear()
		resposta_sem_permissao = self.client.post(reverse('registrar_movimentacao'))
		self.assertEqual(resposta_sem_permissao.status_code, 403)

	def test_cadastrar_lote_cria_entrada_inicial(self):
		permissao = Permission.objects.get(
			content_type__app_label='estoque',
			codename='add_lote',
		)
		self.user.user_permissions.add(permissao)
		hoje = timezone.localdate()
		response = self.client.post(
			reverse('cadastrar_lote'),
			{
				'medicamento': self.medicamento.pk,
				'numero_lote': 'NOVO-001',
				'quantidade': 6,
				'data_fabricacao': (hoje - timedelta(days=10)).isoformat(),
				'data_validade': (hoje + timedelta(days=100)).isoformat(),
			},
			follow=True,
		)

		self.assertRedirects(response, reverse('cadastrar_lote'))
		movimentacao = Movimentacao.objects.get(lote__numero_lote='NOVO-001')
		self.assertEqual(movimentacao.tipo, Movimentacao.Tipo.ENTRADA)
		self.assertEqual(movimentacao.quantidade, 6)
		self.assertEqual(movimentacao.observacao, 'Entrada inicial do lote')
		self.assertContains(response, 'role="status"')
		self.assertContains(response, 'Sucesso: Lote cadastrado com sucesso.')

	def test_cadastro_lote_rejeita_quantidade_zero(self):
		permissao = Permission.objects.get(
			content_type__app_label='estoque',
			codename='add_lote',
		)
		self.user.user_permissions.add(permissao)
		hoje = timezone.localdate()
		response = self.client.post(
			reverse('cadastrar_lote'),
			{
				'medicamento': self.medicamento.pk,
				'numero_lote': 'ZERO-001',
				'quantidade': 0,
				'data_fabricacao': (hoje - timedelta(days=10)).isoformat(),
				'data_validade': (hoje + timedelta(days=100)).isoformat(),
			},
		)
		self.assertEqual(response.status_code, 200)
		self.assertFalse(Lote.objects.filter(numero_lote='ZERO-001').exists())


class ReposicaoTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='consulta',
			password='test-password',
		)
		self.client.force_login(self.user)
		self.hoje = timezone.localdate()

	def criar_medicamento_com_lote(self, nome, minimo, quantidade, validade):
		medicamento = Medicamento.objects.create(
			nome=nome,
			principio_ativo='Ativo de teste',
			concentracao='100 mg',
			forma_farmaceutica='Comprimido',
			estoque_minimo=minimo,
		)
		Lote.objects.create(
			medicamento=medicamento,
			numero_lote=f'REP-{nome}',
			quantidade=quantidade,
			data_fabricacao=self.hoje - timedelta(days=30),
			data_validade=validade,
		)
		return medicamento

	def test_alerta_abaixo_do_minimo_e_lote_vencido_nao_conta(self):
		abaixo = self.criar_medicamento_com_lote(
			'Abaixo', 10, 7, self.hoje + timedelta(days=20)
		)
		self.criar_medicamento_com_lote(
			'Igual', 10, 10, self.hoje + timedelta(days=20)
		)
		self.criar_medicamento_com_lote(
			'Acima', 10, 12, self.hoje + timedelta(days=20)
		)
		vencido = self.criar_medicamento_com_lote(
			'Vencido', 10, 20, self.hoje - timedelta(days=1)
		)

		response = self.client.get(reverse('dashboard'))
		alertas = {item.nome: item for item in response.context['medicamentos_reposicao']}
		self.assertEqual(set(alertas), {abaixo.nome, vencido.nome})
		self.assertEqual(alertas[abaixo.nome].saldo_disponivel, 7)
		self.assertEqual(alertas[abaixo.nome].quantidade_faltante, 3)
		self.assertEqual(alertas[vencido.nome].saldo_disponivel, 0)
		self.assertContains(response, 'Reposição necessária')
		self.assertContains(response, 'class="expiry-card replenishment-card"')
		self.assertContains(response, 'Saldo disponível: 7 unidades.')
		self.assertContains(response, 'faltam 3 unidades')


class RelatorioMovimentacoesTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.user = user_model.objects.create_user(
			username='relatorio',
			password='test-password',
		)
		self.client.force_login(self.user)
		hoje = timezone.localdate()
		self.medicamento_a = Medicamento.objects.create(
			nome='Medicamento A', principio_ativo='Ativo A',
			concentracao='10 mg', forma_farmaceutica='Comprimido',
		)
		self.medicamento_b = Medicamento.objects.create(
			nome='Medicamento B', principio_ativo='Ativo B',
			concentracao='20 mg', forma_farmaceutica='Xarope',
		)
		self.lote_a = self.criar_lote(self.medicamento_a, 'REL-A', hoje)
		self.lote_b = self.criar_lote(self.medicamento_b, 'REL-B', hoje)
		self.criar_movimentacao(self.lote_a, 'entrada', hoje - timedelta(days=5))
		self.criar_movimentacao(self.lote_a, 'saida', hoje - timedelta(days=2))
		self.criar_movimentacao(self.lote_b, 'entrada', hoje)

	def criar_lote(self, medicamento, numero, hoje):
		return Lote.objects.create(
			medicamento=medicamento,
			numero_lote=numero,
			quantidade=10,
			data_fabricacao=hoje - timedelta(days=30),
			data_validade=hoje + timedelta(days=90),
		)

	def criar_movimentacao(self, lote, tipo, dia):
		movimentacao = Movimentacao.objects.create(
			lote=lote,
			tipo=tipo,
			quantidade=2,
			usuario=self.user,
		)
		data_hora = timezone.make_aware(
			datetime.combine(dia, time(hour=12)),
			timezone.get_current_timezone(),
		)
		Movimentacao.objects.filter(pk=movimentacao.pk).update(data_hora=data_hora)
		return movimentacao

	def test_relatorio_filtra_por_tipo_medicamento_e_periodo(self):
		response_tipo = self.client.get(
			reverse('relatorio_movimentacoes'), {'tipo': 'saida'}
		)
		self.assertEqual(response_tipo.context['pagina'].paginator.count, 1)

		response_medicamento = self.client.get(
			reverse('relatorio_movimentacoes'),
			{'medicamento': self.medicamento_a.pk},
		)
		self.assertEqual(response_medicamento.context['pagina'].paginator.count, 2)

		hoje = timezone.localdate()
		response_periodo = self.client.get(
			reverse('relatorio_movimentacoes'),
			{
				'data_inicial': (hoje - timedelta(days=3)).isoformat(),
				'data_final': hoje.isoformat(),
			},
		)
		self.assertEqual(response_periodo.context['pagina'].paginator.count, 2)
		self.assertContains(response_periodo, '<caption>')
		self.assertContains(response_periodo, 'scope="col"')

	def test_relatorio_acessivel_a_usuario_logado_sem_permissao(self):
		response = self.client.get(reverse('relatorio_movimentacoes'))
		self.assertEqual(response.status_code, 200)
		self.assertNotContains(response, 'Registrar movimentação')

	def test_acoes_do_filtro_ficam_agrupadas_na_mesma_linha(self):
		response = self.client.get(reverse('relatorio_movimentacoes'))
		self.assertContains(response, 'class="filter-actions"')
		self.assertContains(response, 'Aplicar filtros')
		self.assertContains(response, 'Limpar filtros')

	def test_registrar_movimentacao_aparece_somente_nas_paginas_de_movimentacoes(self):
		permissao = Permission.objects.get(
			content_type__app_label='estoque',
			codename='add_movimentacao',
		)
		self.user.user_permissions.add(permissao)

		relatorio = self.client.get(reverse('relatorio_movimentacoes'))
		self.assertContains(relatorio, 'Registrar movimentação')
		self.assertContains(
			relatorio,
			f'href="{reverse("registrar_movimentacao")}"',
		)

		for url in (
			reverse('dashboard'),
			reverse('estoque'),
			reverse('listar_lotes'),
		):
			with self.subTest(url=url):
				self.assertNotContains(
					self.client.get(url),
					'Registrar movimentação',
				)

		formulario = self.client.get(reverse('registrar_movimentacao'))
		self.assertContains(formulario, 'Registrar movimentação')


class AcessibilidadeEDataTests(TestCase):
	def test_telas_de_cadastro_nao_repetem_link_de_volta_ao_estoque(self):
		user = get_user_model().objects.create_superuser(
			username='cadastro-admin',
			email='cadastro@example.com',
			password='test-password',
		)
		self.client.force_login(user)

		for url in (
			reverse('cadastrar_medicamento'),
			reverse('cadastrar_lote'),
		):
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertEqual(response.status_code, 200)
				self.assertNotContains(response, 'Voltar ao estoque')
				self.assertContains(response, '<a href="/estoque/">Estoque</a>')

	def test_login_tem_labels_associadas(self):
		response = self.client.get('/')
		conteudo = response.content.decode()
		self.assertRegex(conteudo, r'<label[^>]+for="id_username"')
		self.assertRegex(conteudo, r'<label[^>]+for="id_password"')
		self.assertContains(response, 'autocomplete="username"')
		self.assertContains(response, 'autocomplete="current-password"')

	def test_login_informa_erros_com_role_alert(self):
		response = self.client.post(
			'/', {'username': 'invalido', 'password': 'senha-incorreta'}
		)
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'role="alert"')
		self.assertContains(response, 'Erro:')

	def test_paginas_principais_tem_um_h1(self):
		user = get_user_model().objects.create_superuser(
			username='a11y-admin', email='admin@example.com', password='test-password'
		)
		medicamento = Medicamento.objects.create(
			nome='Teste de título', principio_ativo='Ativo',
			concentracao='10 mg', forma_farmaceutica='Comprimido',
		)
		hoje = timezone.localdate()
		lote = Lote.objects.create(
			medicamento=medicamento, numero_lote='H1-001', quantidade=5,
			data_fabricacao=hoje - timedelta(days=20),
			data_validade=hoje + timedelta(days=90),
		)
		self.client.force_login(user)
		urls = [
			'/', reverse('dashboard'), reverse('estoque'),
			reverse('cadastrar_medicamento'),
			reverse('editar_medicamento', args=[medicamento.pk]),
			reverse('medicamentos_inativos'), reverse('listar_lotes'),
			reverse('cadastrar_lote'), reverse('editar_lote', args=[lote.pk]),
			reverse('registrar_movimentacao'), reverse('relatorio_movimentacoes'),
		]
		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertEqual(response.status_code, 200)
				self.assertEqual(
					len(re.findall(r'<h1(?:\s|>)', response.content.decode())),
					1,
				)

	def test_imagem_informativa_tem_alt_descritivo(self):
		user = get_user_model().objects.create_user(
			username='image-reader', password='test-password'
		)
		self.client.force_login(user)
		Medicamento.objects.create(
			nome='Dipirona', principio_ativo='Dipirona', concentracao='500 mg',
			forma_farmaceutica='Comprimido', imagem='medicamentos/dipirona.png',
		)
		response = self.client.get(reverse('estoque'))
		self.assertContains(response, 'alt="Embalagem de Dipirona 500 mg"')

	def test_calculo_de_validade_respeita_fuso_de_maceio(self):
		instante_utc = datetime(2026, 12, 6, 1, tzinfo=ZoneInfo('UTC'))
		with timezone.override('America/Maceio'):
			with patch('django.utils.timezone.now', return_value=instante_utc):
				self.assertEqual(
					calcular_tempo_validade(date(2026, 12, 5)),
					'Vence hoje',
				)


class FixtureDemoTests(TestCase):
	fixtures = ['dados_demo.json']

	def test_fixture_popula_medicamentos_e_lotes_sem_arquivos(self):
		self.assertEqual(Medicamento.objects.count(), 2)
		self.assertEqual(Lote.objects.count(), 3)
		self.assertEqual(Movimentacao.objects.count(), 3)
		self.assertFalse(Medicamento.objects.exclude(imagem='').exists())
		self.assertFalse(Medicamento.objects.exclude(bula_pdf='').exists())
