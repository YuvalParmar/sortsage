#!/usr/bin/env python3
"""RAG Query Engine for SortSage

Retrieves relevant municipal rule chunks via semantic search and synthesizes cited answers.
"""

import logging

# Add backend to path
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Embedding model
_embedder = None


def get_embedder():
    """Get or create sentence transformer embedder."""
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer

            _embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            logger.info("Loaded sentence-transformers/all-MiniLM-L6-v2 for queries")
        except Exception as e:
            logger.warning(f"Could not load embedder for queries: {e}")
            _embedder = None
    return _embedder


async def retrieve_chunks(
    question: str, city: str, material_type: str = None, top_k: int = 5
) -> list[dict[str, Any]]:
    """Retrieve relevant chunks using semantic search via Supabase RPC."""
    from supabase_client import supabase

    model = get_embedder()
    if model is None:
        logger.warning("No embedder available for semantic search")
        return []

    # Generate query embedding
    query_embedding = model.encode([question], normalize_embeddings=True)[0].tolist()

    # Call Supabase RPC
    params = {"query_embedding": query_embedding, "match_count": top_k}
    if city:
        params["city_filter"] = city
    if material_type:
        params["material_filter"] = material_type

    try:
        response = supabase.rpc("search_municipal_rules", params).execute()
        return response.data or []
    except Exception as e:
        logger.error(f"Semantic search failed: {e}")
        return []


def extract_material_type(question: str) -> str | None:
    """Extract material type from question for filtering."""
    q = question.lower()

    # Priority order - more specific first
    # Check organic first (before metal because "scrap" could match)
    if any(
        w in q
        for w in [
            "organic",
            "food",
            "compost",
            "yard",
            "garden",
            "vegetable",
            "fruit",
            "scraps",
        ]
    ):
        return "organics"
    if any(
        w in q
        for w in [
            "plastic",
            "bottle",
            "container",
            "pet",
            "hdpe",
            "polymer",
            "polypropylene",
            "polyethylene",
        ]
    ):
        return "plastics"
    if any(
        w in q
        for w in ["metal", "can", "aluminum", "steel", "tin", "foil", "aluminium"]
    ):
        return "metals"
    if any(w in q for w in ["glass", "jar"]):
        return "glass"
    if any(w in q for w in ["paper", "cardboard", "box", "newspaper", "magazine"]):
        return "paper"
    return None


def synthesize_answer(
    question: str, chunks: list[dict[str, Any]], city: str
) -> dict[str, Any]:
    """Synthesize answer from retrieved chunks (rule-based for now, LLM-ready)."""
    if not chunks:
        city_name = city.replace("_", " ").title()
        return {
            "answer": f"I couldn't find specific rules for '{question}' in {city_name}. Please check the municipal website or try a more specific question.",
            "confidence": 0.3,
            "citations": [],
        }

    city_name = city.replace("_", " ").title()
    answer_parts = []
    citations = []

    # Use top chunks for answer
    for chunk in chunks[:3]:
        text = chunk["chunk_text"]
        source = chunk.get("source_title", "Municipal rules")
        url = chunk.get("source_url", "")
        similarity = chunk.get("similarity", 0)

        # Extract key info - look for acceptance statements
        text_lower = text.lower()
        if any(
            phrase in text_lower
            for phrase in ["accepted", "not accepted", "accept", "recycl"]
        ):
            answer_parts.append(text)
            citations.append(
                {
                    "source_title": source,
                    "source_url": url,
                    "excerpt": text[:300],
                    "similarity": similarity,
                }
            )

    # If no acceptance statements found, use first chunk
    if not answer_parts:
        answer_parts.append(chunks[0]["chunk_text"])
        citations.append(
            {
                "source_title": chunks[0].get("source_title", "Municipal rules"),
                "source_url": chunks[0].get("source_url", ""),
                "excerpt": chunks[0]["chunk_text"][:300],
                "similarity": chunks[0].get("similarity", 0),
            }
        )

    # Build answer
    answer = f"Based on {city_name} municipal rules: " + " ".join(answer_parts)

    # Calculate confidence from top similarity
    max_sim = max(c.get("similarity", 0.5) for c in citations) if citations else 0.5
    confidence = min(0.9, max_sim)

    return {"answer": answer, "confidence": confidence, "citations": citations}


async def rag_query(question: str, city: str = "san_francisco") -> dict[str, Any]:
    """Main RAG query function: retrieve + synthesize."""
    # Extract material type for filtering
    material_type = extract_material_type(question)

    # Retrieve relevant chunks
    chunks = await retrieve_chunks(question, city, material_type, top_k=5)

    # Synthesize answer
    result = synthesize_answer(question, chunks, city)
    result["retrieved_chunks"] = len(chunks)
    result["material_type_filter"] = material_type

    return result


# Optional: LLM-based synthesis for higher quality answers
async def synthesize_with_llm(
    question: str, chunks: list[dict[str, Any]], city: str
) -> dict[str, Any]:
    """Use LLM to synthesize answer from chunks (optional enhancement)."""
    # This would require an LLM API key (OpenAI, Anthropic, etc.)
    # For now, fallback to rule-based
    return synthesize_answer(question, chunks, city)


if __name__ == "__main__":
    import asyncio

    logging.basicConfig(level=logging.INFO)

    async def test():
        questions = [
            ("Can I recycle PET bottles in San Francisco?", "san_francisco"),
            ("Are aluminum cans accepted in New York?", "new_york"),
            ("Does Seattle have composting for food scraps?", "seattle"),
        ]

        for question, city in questions:
            print(f"\nQ: {question} (city: {city})")
            result = await rag_query(question, city)
            print(f"A: {result['answer']}")
            print(f"Confidence: {result['confidence']:.2f}")
            print(f"Chunks retrieved: {result['retrieved_chunks']}")
            for c in result["citations"]:
                print(f"  Source: {c['source_title']} ({c['similarity']:.2f})")

    asyncio.run(test())
