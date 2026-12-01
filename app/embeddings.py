from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "intfloat/multilingual-e5-small"
)


def embed_document(text: str):
    return model.encode(
        f"passage: {text}",
        normalize_embeddings=True,
    )


def embed_query(text: str):
    return model.encode(
        f"query: {text}",
        normalize_embeddings=True,
    )