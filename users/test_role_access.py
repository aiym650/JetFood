from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from orders.models import DeliveryRoute, MenuItem, Order, PromoCode
from payments.models import Payment
from restaurants.models import Restaurant

User = get_user_model()


@override_settings(ORDER_DELIVERY_FEE='500.00')
class RoleAccessAndUserFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.customer = User.objects.create_user(
            username='flow_customer',
            email='flow_customer@example.com',
            password='Password123!',
            role='customer',
        )
        self.manager = User.objects.create_user(
            username='flow_manager',
            email='flow_manager@example.com',
            password='Password123!',
            role='manager',
        )
        self.courier = User.objects.create_user(
            username='flow_courier',
            email='flow_courier@example.com',
            password='Password123!',
            role='delivery',
        )
        self.admin = User.objects.create_superuser(
            username='flow_admin',
            email='flow_admin@example.com',
            password='Password123!',
            role='admin',
        )
        self.restaurant = Restaurant.objects.create(
            name='Flow Kitchen',
            address='Abay Ave 10',
            opening_time='09:00',
            closing_time='22:00',
            owner=self.manager,
        )
        self.dish = MenuItem.objects.create(
            restaurant=self.restaurant,
            name='Classic Burger',
            category='Burgers',
            price=Decimal('2000.00'),
        )
        self.promo = PromoCode.objects.create(
            code='FLOW10',
            kind='percent',
            value=Decimal('10.00'),
        )

    def test_unauthenticated_endpoints_require_token(self):
        client = APIClient()
        for url in ('/api/auth/profile/', '/api/orders/', '/api/analytics/analysis/', '/api/loyalty/'):
            response = client.get(url)
            self.assertEqual(response.status_code, 401, url)

    def test_role_permissions_for_users_and_analytics(self):
        client = APIClient()

        client.force_authenticate(self.customer)
        customer_users = client.get('/api/auth/users/')
        self.assertEqual(customer_users.status_code, 200)
        self.assertEqual(len(customer_users.data['results']), 1)
        self.assertEqual(customer_users.data['results'][0]['id'], self.customer.id)
        self.assertEqual(client.get('/api/analytics/analysis/').status_code, 403)
        self.assertEqual(
            client.post(f'/api/auth/users/{self.customer.id}/role/', {'role': 'admin'}, format='json').status_code,
            403,
        )

        client.force_authenticate(self.courier)
        self.assertEqual(client.get('/api/analytics/analysis/').status_code, 403)

        client.force_authenticate(self.manager)
        self.assertEqual(client.get('/api/analytics/analysis/').status_code, 200)
        self.assertEqual(
            client.post(f'/api/auth/users/{self.customer.id}/role/', {'role': 'manager'}, format='json').status_code,
            403,
        )

        client.force_authenticate(self.admin)
        self.assertEqual(client.get('/api/auth/users/').status_code, 200)
        self.assertEqual(client.get('/api/analytics/analysis/').status_code, 200)

    def test_promo_quote_validation_and_discount(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        valid_quote = client.post(
            '/api/orders/quote/',
            {'promo_code': 'flow10', 'items': [{'item_id': self.dish.id, 'quantity': 2}]},
            format='json',
        )
        self.assertEqual(valid_quote.status_code, 200, valid_quote.data)
        self.assertEqual(str(valid_quote.data['items_amount']), '4000.00')
        self.assertEqual(str(valid_quote.data['discount_amount']), '400.00')
        self.assertEqual(str(valid_quote.data['total_amount']), '4100.00')

        invalid_quote = client.post(
            '/api/orders/quote/',
            {'promo_code': 'MISSING99', 'items': [{'item_id': self.dish.id, 'quantity': 1}]},
            format='json',
        )
        self.assertEqual(invalid_quote.status_code, 400)
        self.assertEqual(invalid_quote.data.get('promo_error'), 'not_found')
