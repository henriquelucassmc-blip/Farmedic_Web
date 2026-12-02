from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Lote, Medicamento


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
		self.assertEqual(self.lote.quantidade, 25)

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
