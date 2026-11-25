from datetime import timedelta

from django.utils import timezone
from django.test import TestCase
from rest_framework.test import APIClient

from orders.models import MenuItem, Order
from loyalty.models import LedgerEntry, Wallet
from restaurants.models import Restaurant
from users.models import Notification, User
from .models import Review, ReviewDecision


class ReviewApiTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(username="customer", password="pass", role="customer")
        self.courier = User.objects.create_user(username="courier", password="pass", role="delivery")
        self.restaurant = Restaurant.objects.create(
            name="Test Restaurant",
            address="Test 1",
            opening_time="09:00",
            closing_time="22:00",
        )
        self.menu_item = MenuItem.objects.create(
            name="Test Meal",
            category="Main",
            price="10.00",
            restaurant=self.restaurant,
        )
        self.order = Order.objects.create(
            order_number="TEST-1",
            customer=self.customer,
            delivery_person=self.courier,
            status="delivered",
            total_amount="10.00",
            delivery_address="Test address",
        )
        self.order.items.create(
            menu_item=self.menu_item,
            item_name="Test Meal",
            quantity=1,
            price_per_item="10.00",
            subtotal="10.00",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.customer)

    def payload(self):
        return {
            "restaurant_rating": 5,
            "food_rating": 4,
            "courier_rating": 5,
            "delivery_speed_rating": 4,
            "comment": "Excellent food and fast delivery",
        }

    def test_create_review_and_recalculate_rating(self):
        response = self.client.post(f"/api/orders/{self.order.id}/review", self.payload(), format="multipart")
        self.assertEqual(response.status_code, 201)
        self.restaurant.refresh_from_db()
        self.courier.refresh_from_db()
        self.assertEqual(self.restaurant.reviews_count, 1)
        self.assertEqual(self.courier.reviews_count, 1)
        self.assertEqual(float(self.restaurant.avg_rating), 4.5)

    def test_duplicate_review_is_rejected(self):
        first = self.client.post(f"/api/orders/{self.order.id}/review", self.payload(), format="multipart")
        second = self.client.post(f"/api/orders/{self.order.id}/review", self.payload(), format="multipart")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)

    def test_another_user_cannot_create_review(self):
        other = User.objects.create_user(username="other", password="pass", role="customer")
        self.client.force_authenticate(other)
        response = self.client.post(f"/api/orders/{self.order.id}/review", self.payload(), format="multipart")
        self.assertEqual(response.status_code, 403)

    def test_admin_and_manager_can_view_reviews(self):
        def create_review(order, status):
            return Review.objects.create(
                order=order,
                user=self.customer,
                restaurant=self.restaurant,
                courier=self.courier,
                restaurant_rating=5,
                food_rating=4,
                courier_rating=5,
                delivery_speed_rating=4,
                overall_rating=4.5,
                comment=f"Review with status {status}",
                status=status,
            )

        old_review = create_review(self.order, Review.STATUS_PUBLISHED)
        Review.objects.filter(pk=old_review.pk).update(created_at=timezone.now() - timedelta(days=730))
        for index, review_status in enumerate((Review.STATUS_PENDING, Review.STATUS_HIDDEN), start=2):
            order = Order.objects.create(
                order_number=f"TEST-{index}",
                customer=self.customer,
                delivery_person=self.courier,
                status="delivered",
                total_amount="10.00",
                delivery_address="Test address",
            )
            create_review(order, review_status)

        for role in ("admin", "manager"):
            with self.subTest(role=role):
                user = User.objects.create_user(username=f"{role}-review-viewer", password="pass", role=role)
                self.client.force_authenticate(user)
                response = self.client.get("/api/admin/reviews")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    {review["status"] for review in response.data["results"]},
                    {Review.STATUS_PUBLISHED, Review.STATUS_PENDING, Review.STATUS_HIDDEN},
                )

    def test_new_review_notifies_admin_and_manager_and_each_can_open_it(self):
        admin = User.objects.create_user(username="review-notification-admin", role="admin")
        manager = User.objects.create_user(username="review-notification-manager", role="manager")
        created = self.client.post(f"/api/orders/{self.order.id}/review", self.payload(), format="multipart")
        self.assertEqual(created.status_code, 201)
        review_id = created.data["id"]

        review_notifications = Notification.objects.filter(
            title="New restaurant review",
            user__in=(admin, manager),
        )
        self.assertEqual(review_notifications.count(), 2)
        self.assertCountEqual(
            review_notifications.values_list("user__role", flat=True),
            ["admin", "manager"],
        )

        for recipient in (admin, manager):
            with self.subTest(role=recipient.role):
                self.client.force_authenticate(recipient)
                notifications = self.client.get("/api/auth/notifications/")
                self.assertEqual(notifications.status_code, 200)
                results = notifications.data.get("results", notifications.data)
                notification = next(
                    item for item in results if item["title"] == "New restaurant review"
                )
                self.assertEqual(notification["link"], f"/admin?reviewId={review_id}")

                opened_review = self.client.get(f"/api/admin/reviews?review_id={review_id}")
                self.assertEqual(opened_review.status_code, 200)
                review_results = opened_review.data["results"]
                self.assertEqual(len(review_results), 1)
                self.assertEqual(review_results[0]["id"], review_id)

    def test_customer_cannot_view_admin_review_list(self):
        response = self.client.get("/api/admin/reviews")
        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_moderate_reviews(self):
        review = Review.objects.create(
            order=self.order,
            user=self.customer,
            restaurant=self.restaurant,
            courier=self.courier,
            restaurant_rating=5,
            food_rating=4,
            courier_rating=5,
            delivery_speed_rating=4,
            overall_rating=4.5,
            comment="A legacy review awaiting moderation.",
            status=Review.STATUS_PENDING,
        )
        manager = User.objects.create_user(username="review-manager", password="pass", role="manager")
        self.client.force_authenticate(manager)

        response = self.client.patch(
            f"/api/admin/reviews/{review.id}/status",
            {"status": Review.STATUS_PUBLISHED, "updated_at": review.updated_at},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.get(pk=review.id).status, Review.STATUS_PENDING)

    def test_profane_review_is_rejected_without_saving_or_side_effects(self):
        User.objects.create_user(username="review-admin", role="admin")
        User.objects.create_user(username="review-manager", role="manager")
        wallet = Wallet.objects.create(user=self.customer, available=500)
        payload = self.payload()
        payload["comment"] = "This is shit"
        response = self.client.post(f"/api/orders/{self.order.id}/review", payload, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "review_rejected")
        self.assertIn("abusive language", response.data["detail"])
        self.assertFalse(Review.objects.filter(order=self.order).exists())
        self.assertFalse(ReviewDecision.objects.filter(review__order=self.order).exists())
        self.assertFalse(Notification.objects.filter(title="New restaurant review").exists())
        wallet.refresh_from_db()
        self.assertEqual(wallet.available, 500)
        self.assertEqual(LedgerEntry.objects.filter(wallet=wallet).count(), 0)
