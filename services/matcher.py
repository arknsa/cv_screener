from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer(
    "intfloat/e5-base-v2"
)


def semantic_similarity(
    cv_text,
    jd_text,
):
    # Increased from 2500 to 5000 chars to capture full CV context
    cv_text = cv_text[:5000]
    jd_text = jd_text[:1500]

    embeddings = model.encode(
        [cv_text, jd_text],
        normalize_embeddings=True,
    )

    score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]],
    )[0][0]

    return max(0, float(score))
