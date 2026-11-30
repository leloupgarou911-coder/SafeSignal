"""Détection de langue locale et heuristique (aucun appel réseau).

Les messages courts, mixtes et dialectaux restent difficiles à classer. La
détection d'arabe inclut quelques marqueurs fréquents de Darija algérien écrit
en alphabet latin (Arabizi), sans prétendre reconnaître tous les dialectes.
"""
import re
from collections import Counter

ARABIC_SCRIPT = re.compile(r"[\u0600-\u06FF]")
WORD_PATTERN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+")
TOKENS = {
    "fr": set("""le la les un une des du de et est votre vos vous urgent cliquez compte livraison cadeau gagné gagnez banque paiement colis remboursement amende vérifier vérifiez mot passe confirmer confirmez facture sécurité immédiatement bonjour merci svp veuillez bloqué poste algérie algerie baridimob edahabia ccp""".split()),
    "en": set("""the a an and is your you urgent click account delivery gift prize winner bank payment parcel refund fine verify password confirm invoice security immediately hello please suspended claim free update""".split()),
}
# Distinctive common Darija/Algerian Arabizi forms. Require at least two
# matches so a single borrowed word does not relabel an otherwise French text.
ARABIZI_TOKENS = set("""
rani rana rak raki rah rahom wach wech win wina kifach kifech chhal ch7al
3lach 3lah 3andek 3andi ta3i ta3ek ta3na m3a m3ak ma3lich machi
mlih mliha bezaf بزاف dorka derka daba ghodwa demain saha sahha
smahli sma7li khoya khouya kho khti hna hnaيا hadi hada hadak
nheb nhab habbit bghit n7eb n7aws n9der nقدر ndir dir rouhi rohi
""".split())

def detect_language(text: str) -> str:
    """Return fr/en/ar using script and vocabulary clues; uncertain text defaults to French."""
    if not isinstance(text, str) or not text.strip():
        return "fr"
    if ARABIC_SCRIPT.search(text):
        return "ar"

    words = WORD_PATTERN.findall(text.casefold())
    if not words:
        return "fr"

    arabizi_score = sum(word in ARABIZI_TOKENS for word in words)
    if arabizi_score >= 2:
        return "ar"

    counts = Counter()
    for word in words:
        for language in ("fr", "en"):
            if word in TOKENS[language]:
                counts[language] += 1

    if counts["fr"] == counts["en"] == 0:
        return "fr"
    return "fr" if counts["fr"] >= counts["en"] else "en"
