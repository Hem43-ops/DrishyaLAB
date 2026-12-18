import numpy as np
from sklearn.preprocessing import normalize

# Concepts to gently subtract when a user describes a heavy/bad day
HEAVY_CONCEPTS = (
    "tragedy grief death depressing heartbreak despair miserable "
    "funeral loss suicide trauma dark hopeless crying"
)

# Concepts to gently pull toward when relief is needed
RELIEF_CONCEPTS = (
    "comforting heartwarming comedy laughter hope friendship uplifting "
    "feel-good inspiring joy healing lighthearted"
)

NEGATIVE_TRIGGERS = {
    "sad", "depressed", "stressed", "exhausted", "tired", "terrible",
    "bad", "awful", "cry", "crying", "lonely", "heartbroken", "anxious",
    "overwhelmed", "burnout", "burned", "rough", "failed", "failure", "down",
}


def needs_relief(text: str) -> bool:
    """Checks whether the user's day-story signals a need for mood relief."""
    words = set((text or "").lower().replace(",", " ").replace(".", " ").split())
    return bool(words & NEGATIVE_TRIGGERS)


def apply_relief_mapping(query_text: str, q_vec: np.ndarray, tfidf, svd, alpha: float = 0.35, beta: float = 0.25) -> np.ndarray:
    """
    Shifts a raw TF-IDF->SVD query vector away from heavy/tragic themes
    and toward comforting relief themes when the user had a rough day.
    """
    if not needs_relief(query_text):
        return normalize(q_vec)

    heavy_vec = normalize(svd.transform(tfidf.transform([HEAVY_CONCEPTS])))
    relief_vec = normalize(svd.transform(tfidf.transform([RELIEF_CONCEPTS])))

    shifted = q_vec - (alpha * heavy_vec) + (beta * relief_vec)
    return normalize(shifted)