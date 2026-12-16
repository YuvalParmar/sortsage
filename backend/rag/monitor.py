#!/usr/bin/env python3
"""RAG System Monitoring for SortSage"""

import logging

# Add backend to path
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from supabase_client import supabase

logger = logging.getLogger(__name__)


async def rag_health_check() -> dict[str, Any]:
    """Check RAG system health."""
    try:
        # Check chunks table
        chunks_count = (
            supabase.from_("municipal_rules_chunks")
            .select("count", count="exact")
            .execute()
        )

        # Check embeddings coverage
        with_embeddings = (
            supabase.from_("municipal_rules_chunks")
            .select("count", count="exact")
            .not_.is_("embedding", "null")
            .execute()
        )

        # Check cities covered
        cities = (
            supabase.from_("municipal_rules_chunks").select("city").distinct().execute()
        )

        # Check material types covered
        materials = (
            supabase.from_("municipal_rules_chunks")
            .select("material_type")
            .distinct()
            .execute()
        )

        total = chunks_count.count or 0
        with_emb = with_embeddings.count or 0

        return {
            "status": "healthy" if with_emb > 0 else "degraded",
            "total_chunks": total,
            "chunks_with_embeddings": with_emb,
            "embedding_coverage_pct": round((with_emb / max(total, 1)) * 100, 1),
            "cities_covered": [c["city"] for c in (cities.data or [])],
            "material_types_covered": [
                m["material_type"] for m in (materials.data or [])
            ],
        }
    except Exception as e:
        logger.error(f"RAG health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}


if __name__ == "__main__":
    import asyncio

    async def main():
        health = await rag_health_check()
        print("=== RAG Health Check ===")
        for k, v in health.items():
            print(f"  {k}: {v}")

    asyncio.run(main())
