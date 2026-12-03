import logging
import os


def _load_model():
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    logging.getLogger("torch.distributed.elastic.multiprocessing.redirects").addFilter(
        lambda record: (
            record.getMessage()
            != "NOTE: Redirects are currently not supported in MacOs."
        )
    )
    logging.getLogger("huggingface_hub.utils._http").addFilter(
        lambda record: (
            "You are sending unauthenticated requests to the HF Hub"
            not in record.getMessage()
        )
    )

    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("intfloat/multilingual-e5-small")


model = _load_model()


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
