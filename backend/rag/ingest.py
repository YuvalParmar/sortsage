#!/usr/bin/env python3
"""RAG Document Ingestion Pipeline for SortSage

Chunks municipal documents, generates embeddings, stores in Supabase with pgvector.
"""

import json
import logging
import re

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
            logger.info("Loaded sentence-transformers/all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning(f"Could not load embedder: {e}")
            _embedder = None
    return _embedder


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks by words."""
    words = text.split()
    if len(words) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def chunk_by_sections(text: str) -> list[dict[str, Any]]:
    """Smart chunking: split by headings/sections, preserve context."""
    # Split by common heading patterns
    sections = re.split(r"\n(?=\d+\.|\d+\.\d+|[A-Z][A-Z\s]+:|#{1,3}\s)", text)
    chunks = []
    for section in sections:
        section = section.strip()
        if len(section) < 50:
            continue
        sub_chunks = chunk_text(section)
        for i, chunk in enumerate(sub_chunks):
            chunks.append(
                {
                    "text": chunk,
                    "section_header": section[:100] if section else "",
                    "chunk_index": i,
                }
            )
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts."""
    model = get_embedder()
    if model is None:
        logger.warning("No embedder available, returning zero vectors")
        return [[0.0] * 384 for _ in texts]

    embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings.tolist()


async def ingest_document(
    city: str,
    material_type: str,
    text: str,
    source_url: str = "",
    source_title: str = "",
    polymer_code: str = None,
    metadata: dict = None,
) -> int:
    """Chunk document, generate embeddings, store in Supabase."""
    from supabase_client import supabase

    chunks = chunk_by_sections(text)
    if not chunks:
        return 0

    chunk_texts = [c["text"] for c in chunks]
    embeddings = embed_texts(chunk_texts)

    records = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        records.append(
            {
                "city": city,
                "material_type": material_type,
                "polymer_code": polymer_code,
                "chunk_text": chunk["text"],
                "chunk_index": chunk["chunk_index"],
                "source_url": source_url,
                "source_title": source_title,
                "embedding": embedding,
                "metadata": metadata or {},
            }
        )

    try:
        # Batch insert
        response = supabase.from_("municipal_rules_chunks").insert(records).execute()
        count = len(response.data) if response.data else 0
        logger.info(f"Ingested {count} chunks for {city}/{material_type}")
        return count
    except Exception as e:
        logger.error(f"Failed to ingest chunks: {e}")
        return 0


async def ingest_scraped_rules(city: str, scraped_data: dict, source_url: str) -> int:
    """Ingest rules from scraper output."""
    total_count = 0

    for material_type, rules in scraped_data.items():
        if not isinstance(rules, dict):
            continue

        if material_type == "plastics":
            for code, accepted in rules.items():
                text = f"{material_type.title()} rules for {city}: Polymer #{code}: {'Accepted' if accepted else 'Not accepted'}."
                count = await ingest_document(
                    city,
                    "plastics",
                    text,
                    source_url,
                    f"{city} {material_type} rules",
                    code,
                )
                total_count += count

        elif material_type == "metals":
            for metal, accepted in rules.items():
                text = f"{material_type.title()} rules for {city}: {metal}: {'Accepted' if accepted else 'Not accepted'}."
                count = await ingest_document(
                    city, "metals", text, source_url, f"{city} {material_type} rules"
                )
                total_count += count

        elif material_type == "organics":
            accepted = rules.get("accepted", False)
            compost_bins = rules.get("compost_bins", False)
            methane = rules.get("methane_potential", "N/A")
            text = (
                f"{material_type.title()} rules for {city}: "
                f"Accepted: {accepted}. Compost bins: {compost_bins}. "
                f"Methane potential: {methane}."
            )
            count = await ingest_document(
                city, "organics", text, source_url, f"{city} {material_type} rules"
            )
            total_count += count

        elif material_type in ["glass", "paper"]:
            text = f"{material_type.title()} rules for {city}: {json.dumps(rules)}."
            count = await ingest_document(
                city, material_type, text, source_url, f"{city} {material_type} rules"
            )
            total_count += count

    return total_count


async def reingest_all_cities():
    """Re-ingest all cities from scrapers."""
    from scraper.new_york import scrape_new_york_rules
    from scraper.san_francisco import scrape_san_francisco_rules
    from scraper.seattle import scrape_seattle_rules

    cities = {
        "san_francisco": (scrape_san_francisco_rules, "https://sfenvironment.org/"),
        "new_york": (scrape_new_york_rules, "https://www.nyc.gov/"),
        "seattle": (scrape_seattle_rules, "https://www.seattle.gov/"),
    }

    results = {}
    for city, (scraper, url) in cities.items():
        logger.info(f"Ingesting {city}...")
        try:
            data = await scraper()
            count = await ingest_scraped_rules(city, data, url)
            results[city] = count
            logger.info(f"  Inserted {count} chunks")
        except Exception as e:
            logger.error(f"  Failed to ingest {city}: {e}")
            results[city] = 0

    return results


if __name__ == "__main__":
    import asyncio

    logging.basicConfig(level=logging.INFO)

    async def main():
        results = await reingest_all_cities()
        print("\n=== Ingestion Summary ===")
        for city, count in results.items():
            print(f"  {city}: {count} chunks")

    asyncio.run(main())
