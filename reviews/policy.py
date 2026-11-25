"""Conservative local screening, not a guarantee of detecting abusive content."""
import re
from django.db import transaction
from .moderation import (
    contains_link,
    contains_profanity,
    has_excessive_symbols,
    has_meaningless_text,
    has_repeated_content,
    normalize_text,
)
from .models import Review, ReviewDecision
from .services import recalculate_rating


def screen(text):
    text = text or ""
    normalized = normalize_text(text)
    if re.search(
        r"\b(?:i will|i am going to|i ll)?\s*(?:kill|hurt|murder|attack|shoot|stab)\s+(?:you|him|her|them)\b"
        r"|\bi hope (?:you )?die\b|\byou deserve to die\b"
        r"|\b(?:я\s+)?(?:тебя\s+)?(?:убью|убить|уничтожу|пристрелю|зарежу)\b"
        r"|\bсмерть\s+всем\b"
        r"|\b(?:мен\s+)?сени\s+(?:олтиремин|жоямын)\b|\болтир\w*\b",
        normalized,
    ):
        return None, 'Review rejected: threats are not allowed.'
    if contains_profanity(normalized):
        return None, 'Review rejected: abusive language is not allowed.'
    if (
        contains_link(text)
        or re.search(r"\b\S+@\S+\.\S+|(?:\+?\d[ ()-]*){9,}", text, flags=re.IGNORECASE)
        or re.search(
            r"\b(buy now|free money|go back to your country|all .* are inferior|"
            r"nigger\w*|faggot\w*|retard\w*)\b|\b(купи сейчас|все .* недолюди)\b",
            normalized,
        )
    ):
        return None, 'Review rejected: spam, personal information, or discriminatory content is not allowed.'
    if (
        has_excessive_symbols(text)
        or has_repeated_content(text)
        or has_meaningless_text(text)
        or re.search(r"(.)\1{7,}", text, flags=re.UNICODE)
    ):
        return None, 'Review rejected: meaningless or repeated text is not allowed.'
    return Review.STATUS_PUBLISHED, 'Passed local screening.'


def record_decision(review, previous, reason, actor=None):
    ReviewDecision.objects.create(review=review, review_reference=review.pk,
        actor=actor, previous_status=previous, status=review.status, reason=reason, comment_snapshot=review.comment or '')


@transaction.atomic
def decide(review_id, status, reason, actor, expected_updated_at=None):
    review = Review.objects.select_for_update().get(pk=review_id)
    if expected_updated_at is not None:
        from django.utils.dateparse import parse_datetime
        from rest_framework.exceptions import APIException
        expected = parse_datetime(str(expected_updated_at))
        if expected != review.updated_at:
            conflict = APIException('Review changed. Reload it before making a moderation decision.')
            conflict.status_code = 409
            raise conflict
    previous = review.status
    review.status, review.moderation_reason = status, reason
    review.save(update_fields=['status', 'moderation_reason', 'updated_at'])
    record_decision(review, previous, reason, actor)
    recalculate_rating(review.restaurant_id, review.courier_id)
    return review
