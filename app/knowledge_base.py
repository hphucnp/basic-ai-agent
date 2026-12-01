import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from app.embeddings import embed_query

load_dotenv()


def search_policy(query: str) -> dict:
    embedding = embed_query(query)

    with psycopg.connect(
        os.environ["DATABASE_URL"]
    ) as conn:

        register_vector(conn)

        rows = conn.execute(
            """
            SELECT
                source,
                content,
                1 - (embedding <=> %s) AS similarity
            FROM policies
            ORDER BY embedding <=> %s
            LIMIT 3
            """,
            (embedding, embedding),
        ).fetchall()

    return {
        "documents": [
            {
                "source": row[0],
                "content": row[1],
                "similarity": float(row[2]),
            }
            for row in rows
        ]
    }