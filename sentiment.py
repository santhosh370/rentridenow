"""Small rule-based sentiment check for reviews.

No external model needed. It counts positive/negative words, flips a word
when it follows a negation ("not good"), and nudges the score with the star
rating. Good enough for a college project; swap in a trained model later.
"""
import re

POSITIVE = {
    "good", "great", "excellent", "amazing", "smooth", "clean", "comfortable",
    "best", "perfect", "love", "loved", "nice", "awesome", "friendly", "helpful",
    "easy", "fast", "reliable", "affordable", "happy", "recommend", "fantastic",
    "well", "safe", "polite", "wonderful",
}
NEGATIVE = {
    "bad", "poor", "worst", "dirty", "late", "rude", "slow", "broken", "terrible",
    "awful", "costly", "expensive", "noisy", "damaged", "problem", "issue",
    "disappointed", "unsafe", "waste", "horrible", "delay", "delayed", "cheat",
}
NEGATIONS = {"not", "no", "never", "hardly", "isn't", "wasn't", "don't", "didn't"}


def analyse(comment, rating):
    words = re.findall(r"[a-z']+", comment.lower())
    score = 0
    for i, w in enumerate(words):
        s = 1 if w in POSITIVE else -1 if w in NEGATIVE else 0
        if s and i > 0 and words[i - 1] in NEGATIONS:
            s = -s
        score += s
    score += rating - 3
    if score > 0:
        return "positive"
    if score < 0:
        return "negative"
    return "neutral"
