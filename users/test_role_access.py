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

    def test_jetpoints_cashback_accrual_on_delivered_cash_order(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        before = client.get('/api/loyalty/')
        self.assertEqual(before.status_code, 200)
        self.assertEqual(str(before.data['available']), '0.00')

        quote_resp = client.post(
            '/api/orders/quote/',
            {'items': [{'item_id': self.dish.id, 'quantity': 2}]},
            format='json',
        )
        self.assertEqual(quote_resp.status_code, 200)
        self.assertEqual(str(quote_resp.data['cashback_forecast']), '200.00')

        order_resp = client.post(
            '/api/orders/',
            {
                'delivery_address': 'Abay Ave 10, Apt 12',
                'payment_method': 'cash',
                'items': [{'item_id': self.dish.id, 'quantity': 2}],
            },
            format='json',
            HTTP_IDEMPOTENCY_KEY='denis-jetpoints-1',
        )
        self.assertEqual(order_resp.status_code, 201, order_resp.data)
        order = Order.objects.get(pk=order_resp.data['id'])
        payment = Payment.objects.get(order=order)

        client.force_authenticate(self.manager)
        self.assertEqual(
            client.post(f'/api/orders/{order.id}/assign/', {'delivery_person_id': self.courier.id}, format='json').status_code,
            200,
        )
        for next_status in ('preparing', 'ready_for_pickup'):
            self.assertEqual(
                client.post(f'/api/orders/{order.id}/status/', {'status': next_status}, format='json').status_code,
                200,
            )

        client.force_authenticate(self.courier)
        DeliveryRoute.objects.create(
            order=order,
            origin_address=self.restaurant.address,
            origin_latitude=43.238949,
            origin_longitude=76.889709,
            destination_latitude=43.245000,
            destination_longitude=76.915000,
            route_distance_meters=1800,
            estimated_duration_seconds=450,
        )
        for next_status in ('delivering', 'delivered'):
            self.assertEqual(
                client.post(f'/api/orders/{order.id}/status/', {'status': next_status}, format='json').status_code,
                200,
            )
        self.assertEqual(client.post(f'/api/payments/{payment.id}/confirm-cash/', {}, format='json').status_code, 200)

        client.force_authenticate(self.customer)
        after = client.get('/api/loyalty/')
        self.assertEqual(after.status_code, 200)
        self.assertEqual(str(after.data['available']), '200.00')

    def test_end_to_end_role_order_user_flow(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        order_resp = client.post(
            '/api/orders/',
            {
                'delivery_address': 'Abay Ave 10, Apt 5',
                'payment_method': 'cash',
                'promo_code': 'FLOW10',
                'items': [{'item_id': self.dish.id, 'quantity': 2}],
                'total_amount': '1.00',
            },
            format='json',
            HTTP_IDEMPOTENCY_KEY='denis-userflow-1',
        )
        self.assertEqual(order_resp.status_code, 201, order_resp.data)
        order = Order.objects.get(pk=order_resp.data['id'])
        self.assertEqual(order.total_amount, Decimal('4100.00'))
        self.assertEqual(order.status, 'pending')

        client.force_authenticate(self.manager)
        self.assertEqual(
            client.post(f'/api/orders/{order.id}/assign/', {'delivery_person_id': self.courier.id}, format='json').status_code,
            200,
        )
        for next_status in ('preparing', 'ready_for_pickup'):
            self.assertEqual(
                client.post(f'/api/orders/{order.id}/status/', {'status': next_status}, format='json').status_code,
                200,
            )

        client.force_authenticate(self.courier)
        DeliveryRoute.objects.create(
            order=order,
            origin_address=self.restaurant.address,
            origin_latitude=43.238949,
            origin_longitude=76.889709,
            destination_latitude=43.245000,
            destination_longitude=76.915000,
            route_distance_meters=2400,
            estimated_duration_seconds=600,
        )
        for next_status in ('delivering', 'delivered'):
            self.assertEqual(
                client.post(f'/api/orders/{order.id}/status/', {'status': next_status}, format='json').status_code,
                200,
            )

        client.force_authenticate(self.customer)
        confirm = client.post(f'/api/orders/{order.id}/confirm-delivery/', {}, format='json')
        self.assertEqual(confirm.status_code, 200, confirm.data)
        self.assertEqual(confirm.data.get('status'), 'delivered')
        order.refresh_from_db()
        self.assertEqual(order.status, 'delivered')
        self.assertIsNotNone(order.delivery_confirmed_at)
