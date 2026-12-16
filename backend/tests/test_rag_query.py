#!/usr/bin/env python3
"""RAG Query Tests for SortSage"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


import pytest


@pytest.mark.asyncio
async def test_rag_query_returns_cited_answer():
    """Test that RAG query returns structured answer with citations."""
    from rag.query import rag_query

    result = await rag_query(
        "Can I recycle PET bottles in San Francisco?", "san_francisco"
    )

    assert "answer" in result
    assert "confidence" in result
    assert "citations" in result
    assert "retrieved_chunks" in result
    assert "material_type_filter" in result

    # Answer should be a string
    assert isinstance(result["answer"], str)
    assert len(result["answer"]) > 0

    # Confidence should be a float between 0 and 1
    assert isinstance(result["confidence"], (int, float))
    assert 0 <= result["confidence"] <= 1

    # Citations should be a list
    assert isinstance(result["citations"], list)


@pytest.mark.asyncio
async def test_rag_query_with_different_cities():
    """Test RAG query works for all supported cities."""
    from rag.query import rag_query

    cities = ["san_francisco", "new_york", "seattle"]
    question = "Can I recycle aluminum cans?"

    for city in cities:
        result = await rag_query(question, city)
        assert "answer" in result
        assert isinstance(result["answer"], str)


@pytest.mark.asyncio
async def test_extract_material_type():
    """Test material type extraction from questions."""
    from rag.query import extract_material_type

    assert extract_material_type("Can I recycle plastic bottles?") == "plastics"
    assert extract_material_type("What about aluminum cans?") == "metals"
    assert extract_material_type("Food scraps composting") == "organics"
    assert extract_material_type("Glass jars recycling") == "glass"
    assert extract_material_type("Cardboard boxes") == "paper"
    assert extract_material_type("Random question") is None


@pytest.mark.asyncio
async def test_synthesize_answer():
    """Test answer synthesis from chunks."""
    from rag.query import synthesize_answer

    # Mock chunks
    chunks = [
        {
            "chunk_text": "Plastic rules for San Francisco: PET #1: Accepted.",
            "source_title": "SF Plastic Rules",
            "source_url": "https://sf.gov/plastic",
            "similarity": 0.85,
        },
        {
            "chunk_text": "Metal rules for San Francisco: Aluminum: Accepted.",
            "source_title": "SF Metal Rules",
            "source_url": "https://sf.gov/metal",
            "similarity": 0.75,
        },
    ]

    result = synthesize_answer("Can I recycle PET bottles?", chunks, "san_francisco")

    assert "answer" in result
    assert "confidence" in result
    assert "citations" in result
    assert len(result["citations"]) > 0
    assert result["confidence"] > 0.5


@pytest.mark.asyncio
async def test_synthesize_answer_empty_chunks():
    """Test answer synthesis with no chunks returns fallback."""
    from rag.query import synthesize_answer

    result = synthesize_answer("Can I recycle unicorns?", [], "san_francisco")

    assert "answer" in result
    assert "confidence" in result
    assert "citations" in result
    assert len(result["citations"]) == 0
    assert result["confidence"] == 0.3
    assert "couldn't find" in result["answer"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
