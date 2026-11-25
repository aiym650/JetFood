import re
import threading
import unicodedata
from collections import Counter
from django.db import transaction


PROFANITY = {
    "бля", "бляд", "сука", "сукин", "хуйн", "хуй", "пизд", "мудак", "дерьмо", "говно",
    "shit", "fuck", "bitch", "asshole", "damn", "loser", "алаяк", "сокыр",
}
PROFANITY_PREFIXES = {
    "бляд", "сук", "хуй", "пизд", "мудак", "дерьм", "говно",
    "shit", "fuck", "bitch", "asshole", "алаяк", "сокыр",
}
POSITIVE = {"good", "great", "excellent", "love", "awesome", "хорош", "отлич", "супер", "вкусн", "рахмет", "жақсы"}
NEGATIVE = {"bad", "terrible", "awful", "hate", "плох", "ужас", "мерз", "жаман", "нашар", "хуже"}
VOWELS = set("aeiouyаеёиоуыэюя")
KEYBOARD_ROWS = (
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
    "йцукенгшщзхъ",
    "фывапролджэ",
    "ячсмитьбю",
)


def normalize_text(text):
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = text.replace("ё", "е").replace("ү", "у").replace("ұ", "у").replace("і", "и").replace("ң", "н").replace("ғ", "г").replace("қ", "к").replace("ә", "а").replace("ө", "о").replace("һ", "h")
    text = re.sub(r"[^a-zа-я0-9\s]", " ", text)
    return " ".join(text.split())


def contains_profanity(text):
    tokens = re.findall(r"[a-zа-я]+", normalize_text(text), flags=re.UNICODE)
    return any(
        token in PROFANITY or any(token.startswith(root) for root in PROFANITY_PREFIXES)
        or token in {"shits", "shitty", "shitting", "damned", "losers"}
        for token in tokens
    )


def contains_link(text):
    normalized = unicodedata.normalize("NFKC", text or "").casefold()
    return bool(re.search(r"(?:https?://|www\.)\S+", normalized))


def has_excessive_symbols(text):
    text = unicodedata.normalize("NFKC", text or "")
    symbols = [
        char for char in text
        if unicodedata.category(char)[0] in {"P", "S"}
    ]
    visible = [char for char in text if not char.isspace()]
    if len(symbols) >= 8 and len(symbols) / max(len(visible), 1) >= 0.3:
        return True
    return bool(re.search(r"([^\w\s])\1{5,}", text, flags=re.UNICODE))


def has_repeated_content(text):
    normalized = unicodedata.normalize("NFKC", text or "").casefold()
    tokens = re.findall(r"[^\W_]+(?:['’][^\W_]+)*", normalized, flags=re.UNICODE)

    if any(count >= 4 for count in Counter(tokens).values()):
        return True

    for phrase_length in range(1, min(6, len(tokens) // 3) + 1):
        for start in range(len(tokens) - phrase_length * 2):
            phrase = tokens[start:start + phrase_length]
            if (
                phrase == tokens[start + phrase_length:start + phrase_length * 2]
                and phrase == tokens[start + phrase_length * 2:start + phrase_length * 3]
            ):
                return True

    sentences = re.split(r"[.!?。！？]+", normalized)
    sentence_counts = {}
    for sentence in sentences:
        words = tuple(re.findall(r"[^\W_]+(?:['’][^\W_]+)*", sentence, flags=re.UNICODE))
        if len(words) >= 4:
            sentence_counts[words] = sentence_counts.get(words, 0) + 1
            if sentence_counts[words] >= 2:
                return True
    return False


def has_meaningless_text(text):
    tokens = re.findall(r"[a-zа-я]+", normalize_text(text), flags=re.UNICODE)
    if not tokens:
        return True

    keyboard_rows = tuple(set(row) for row in KEYBOARD_ROWS)
    letters = "".join(tokens)
    vowel_count = sum(char in VOWELS for char in letters)
    if len(letters) >= 14 and vowel_count / len(letters) < 0.24:
        return True

    for token in tokens:
        token_letters = set(token)
        if len(token) >= 7 and any(
            len(token_letters) >= 7 and token_letters.issubset(row)
            for row in keyboard_rows
        ):
            return True
        if len(token) >= 8 and not any(char in VOWELS for char in token):
            return True
        consonant_run = 0
        for char in token:
            consonant_run = 0 if char in VOWELS else consonant_run + 1
            if consonant_run >= 6:
                return True
        if re.search(r"(.)\1{5,}", token):
            return True
        token_vowels = sum(char in VOWELS for char in token)
        if len(token) >= 10 and token_vowels / len(token) < 0.15:
            return True
        if len(token) >= 14 and token_vowels / len(token) < 0.24:
            return True
    return False


def detect_sentiment(text):
    normalized = normalize_text(text)
    positive = sum(normalized.count(word) for word in POSITIVE)
    negative = sum(normalized.count(word) for word in NEGATIVE)
    if positive > negative:
        return "positive"
    if negative > positive:
        return "negative"
    return "neutral"


def analyze_sentiment_async(review_id):
    def run():
        from .models import Review
        try:
            review = Review.objects.filter(pk=review_id).first()
            if not review:
                return
            sentiment = detect_sentiment(review.comment)
            with transaction.atomic():
                review.sentiment = sentiment
                review.save(update_fields=["sentiment", "updated_at"])
        except Exception:
            return

    threading.Thread(target=run, daemon=True).start()
