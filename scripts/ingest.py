import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from app.embeddings import embed_document

load_dotenv()

policies = [
    (
        "return-policy",
        "Customers may return unopened products "
        "within 30 days of delivery.",
    ),
    (
        "laptop-warranty",
        "Laptops include a 12-month warranty "
        "for manufacturing defects.",
    ),
    (
        "shipping-policy",
        "Standard shipping takes 3 to 5 business days.",
    ),
    (
        "refund-policy",
        "Approved refunds are processed "
        "within 7 business days.",
    ),
]


def ingest():
    with psycopg.connect(
        os.environ["DATABASE_URL"]
    ) as conn:

        conn.execute(
            "CREATE EXTENSION IF NOT EXISTS vector"
        )

        register_vector(conn)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS policies (
                id BIGSERIAL PRIMARY KEY,
                source TEXT UNIQUE NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(384) NOT NULL
            )
        """)

        for source, content in policies:
            embedding = embed_document(content)

            conn.execute(
                """
                INSERT INTO policies
                    (source, content, embedding)
                VALUES (%s, %s, %s)
                ON CONFLICT (source) DO UPDATE SET
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding
                """,
                (source, content, embedding),
            )


if __name__ == "__main__":
    ingest()