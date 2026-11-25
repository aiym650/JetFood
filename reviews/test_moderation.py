from .tests import ReviewApiTests
from .models import Review, ReviewDecision
from .policy import decide, screen
from .moderation import contains_profanity, has_meaningless_text, has_repeated_content
from users.models import User


from django.test import TestCase


class ModerationTests(TestCase):
    setUp = ReviewApiTests.setUp
    payload = ReviewApiTests.payload

    def test_normal_negative_feedback_is_published(self):
        status, _ = screen('The food was cold and delivery was bad.')
        self.assertEqual(status, Review.STATUS_PUBLISHED)

    def test_normal_english_russian_and_kazakh_reviews_are_published(self):
        reviews = [
            'The food was delicious and the delivery arrived quickly.',
            'Еда была очень вкусной, а доставка приехала быстро.',
            'Тамақ дәмді, жеткізу жылдам болды. Отбасымызбен келдік.',
        ]
        for text in reviews:
            with self.subTest(text=text):
                self.assertEqual(screen(text)[0], Review.STATUS_PUBLISHED)

    def test_profanity_is_detected_and_rejected(self):
        for text in ['This food is shit.', 'Это сука плохое место.', 'Бұл жер алаяқ.']:
            with self.subTest(text=text):
                self.assertTrue(contains_profanity(text))
                self.assertIsNone(screen(text)[0])

        self.assertFalse(contains_profanity('The shiitake mushrooms were excellent.'))
        self.assertEqual(
            screen('The shiitake mushrooms were excellent.')[0],
            Review.STATUS_PUBLISHED,
        )

    def test_gibberish_and_repeated_words_are_rejected(self):
        gibberish_samples = [
            'reyfbrfvberuvberjhjrbv',
            'asdfghjklz',
            'aaaaaaaaaa',
            'xqzvplkm',
            'xqzvplkmae',
        ]
        repeated = 'bad bad bad bad'

        self.assertTrue(has_repeated_content(repeated))
        for gibberish in gibberish_samples:
            with self.subTest(text=gibberish):
                self.assertTrue(has_meaningless_text(gibberish))
                self.assertIsNone(screen(gibberish)[0])
        self.assertIsNone(screen(repeated)[0])

    def test_english_and_russian_keyboard_mashes_are_rejected(self):
        keyboard_mashes = [
            'qwertyuiop',
            'asdfghjkl',
            'etqwrytuop',
            'йцукенгшщзх',
            'фывапролджэ',
            'ячсмитьбю',
        ]
        for text in keyboard_mashes:
            with self.subTest(text=text):
                self.assertTrue(has_meaningless_text(text))
                self.assertIsNone(screen(text)[0])

        self.assertEqual(screen('The repertoire was excellent.')[0], Review.STATUS_PUBLISHED)

    def test_threats_in_english_russian_and_kazakh_are_rejected(self):
        threats = [
            'I will kill you.',
            'I hope you die.',
            'Я тебя убью.',
            'Я тебя зарежу.',
            'Мен сені өлтіремін.',
        ]
        for text in threats:
            with self.subTest(text=text):
                self.assertIsNone(screen(text)[0])

    def test_links_personal_information_threats_and_discrimination_are_rejected(self):
        for text in ['Visit https://spam.example for free money', 'Call me +77011234567 please', 'All people are inferior', 'I will kill you when you arrive']:
            self.assertIsNone(screen(text)[0])

    def test_links_symbol_spam_and_repeated_content_are_rejected(self):
        suspicious_reviews = [
            'Visit http://spam.example for details',
            'Visit HTTPS://spam.example for details',
            'Visit www.spam.example for details',
            'The food was good!!!!!!',
            '!!!@@@###$$$%%%^^^&&&***',
            'good good good',
            'very nice very nice very nice',
            'The food was fresh and tasty. The food was fresh and tasty.',
        ]
        for text in suspicious_reviews:
            with self.subTest(text=text):
                self.assertIsNone(screen(text)[0])

    def test_valid_reviews_with_normal_punctuation_and_repeated_words_are_published(self):
        valid_reviews = [
            'The food was delicious! The delivery was quick, too.',
            'Good food and good service. I would recommend this restaurant.',
            'Very nice, very nice meal overall.',
        ]
        for text in valid_reviews:
            with self.subTest(text=text):
                self.assertEqual(screen(text)[0], Review.STATUS_PUBLISHED)

    def test_gibberish_review_is_rejected_before_save_or_publication(self):
        comments = [
            'The restaurant qwertyuiop served dinner well.',
            'Our meal had asdfghjkl but service was fast.',
            'The food was etqwrytuop and delivery was quick.',
            'Еда была йцукенгшщзх, а доставка приехала быстро.',
            'Еда была фывапролджэ, а доставка приехала быстро.',
            'Еда была ячсмитьбю, а доставка приехала быстро.',
            'The food was xqzvplkm and service was quick.',
        ]
        for comment in comments:
            with self.subTest(comment=comment):
                response = self.client.post(
                    f'/api/orders/{self.order.pk}/review',
                    {**self.payload(), 'comment': comment},
                    format='json',
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data['code'], 'review_rejected')
                self.assertIn('meaningless or repeated text', response.data['detail'])
        self.assertFalse(Review.objects.filter(order=self.order).exists())
        public_reviews = self.client.get(f'/api/restaurants/{self.restaurant.pk}/reviews')
        self.assertEqual(public_reviews.status_code, 200)
        self.assertEqual(public_reviews.data['results'], [])

    def test_rejected_threat_edit_leaves_existing_review_unchanged(self):
        created = self.client.post(
            f'/api/orders/{self.order.pk}/review',
            self.payload(),
            format='json',
        )
        edited = self.client.patch(
            f"/api/reviews/{created.data['id']}",
            {'comment': 'I will kill you.'},
            format='json',
        )

        self.assertEqual(edited.status_code, 400)
        self.assertEqual(edited.data['code'], 'review_rejected')
        self.assertIn('threats', edited.data['detail'])
        existing_review = Review.objects.get(pk=created.data['id'])
        self.assertEqual(existing_review.status, Review.STATUS_PUBLISHED)
        self.assertEqual(existing_review.comment, self.payload()['comment'])
        public_reviews = self.client.get(f'/api/restaurants/{self.restaurant.pk}/reviews')
        self.assertIn(created.data['id'], {item['id'] for item in public_reviews.data['results']})

    def test_text_length_and_fractional_rating_are_rejected(self):
        for updates in [{'comment': 'short'}, {'comment': 'a'*1001}, {'food_rating': 2.5}]:
            response = self.client.post(f'/api/orders/{self.order.pk}/review', {**self.payload(), **updates}, format='json')
            self.assertEqual(response.status_code, 400, response.data)

    def test_valid_edit_is_published_and_recalculates_rating(self):
        response = self.client.post(f'/api/orders/{self.order.pk}/review', self.payload(), format='json')
        review_id = response.data['id']
        edited = self.client.patch(f'/api/reviews/{review_id}', {'comment': 'The food was cold and not tasty.'}, format='json')
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.data['status'], Review.STATUS_PUBLISHED)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.reviews_count, 1)
        self.assertEqual(ReviewDecision.objects.filter(review_id=review_id).count(), 2)

    def test_other_user_cannot_edit_and_own_list_is_private(self):
        response = self.client.post(f'/api/orders/{self.order.pk}/review', self.payload(), format='json')
        self.client.force_authenticate(User.objects.create_user(username='foreign-reviewer'))
        self.assertEqual(self.client.patch(f"/api/reviews/{response.data['id']}", {'comment': 'Changed by another person'}, format='json').status_code, 403)
        self.assertEqual(self.client.get('/api/reviews/mine/').data, [])

    def test_rejection_reason_and_history_then_author_correction(self):
        response = self.client.post(f'/api/orders/{self.order.pk}/review', self.payload(), format='json')
        review = Review.objects.get(pk=response.data['id'])
        decide(review.pk, Review.STATUS_HIDDEN, 'Remove the private phone number.', self.customer)
        self.assertIn('private phone', self.client.get('/api/reviews/mine/').data[0]['moderation_reason'])
        edited = self.client.patch(f'/api/reviews/{review.pk}', {'comment': 'The meal was cold but the courier was kind.'}, format='json')
        self.assertEqual(edited.data['status'], Review.STATUS_PUBLISHED)

    def test_valid_review_is_published_when_old_provider_setting_is_unavailable(self):
        from django.test import override_settings
        with override_settings(REVIEW_MODERATION_PROVIDER='unavailable'):
            self.assertEqual(screen('A reasonable and useful review.')[0], Review.STATUS_PUBLISHED)

    def test_old_moderation_decision_cannot_publish_a_revised_text(self):
        response = self.client.post(f'/api/orders/{self.order.pk}/review', self.payload(), format='json')
        old_version = response.data['updated_at']
        self.client.patch(f"/api/reviews/{response.data['id']}", {'comment': 'Revised review text to moderate again.'}, format='json')
        admin = User.objects.create_user(username='review-admin', role='admin')
        self.client.force_authenticate(admin)
        decision = self.client.patch(f"/api/admin/reviews/{response.data['id']}/status", {'status': 'published', 'updated_at': old_version}, format='json')
        self.assertEqual(decision.status_code, 409)
        self.assertEqual(Review.objects.get(pk=response.data['id']).status, Review.STATUS_PUBLISHED)
