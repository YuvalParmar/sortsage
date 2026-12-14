"""Supabase client for SortSage - replaces in-memory knowledge store"""
import os
import sys
import logging
from supabase import create_client, Client
from typing import Dict, Any, List, Optional
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

# Supabase configuration from environment variables
# Production deployment REQUIRES these to be set via .env
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# Fail secure in production mode
if ENVIRONMENT == "production":
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "FATAL: SUPABASE_URL and SUPABASE_ANON_KEY must be set via environment variables "
            "in production mode. Set them via .env file or environment variables."
        )
else:
    # Development/demo mode: warn but continue with defaults
    if not SUPABASE_URL or not SUPABASE_KEY:
        logger.warning(
            "SUPABASE_URL and SUPABASE_ANON_KEY not set. Using demo defaults. "
            "Set these environment variables for production."
        )
        SUPABASE_URL = SUPABASE_URL or "https://demo.supabase.co"
        SUPABASE_KEY = SUPABASE_KEY or "demo-key-only"

# Create Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


async def get_municipal_rules(city: str, material_type: str) -> Optional[Dict[str, Any]]:
    """Fetch municipal rules for a specific city and material type from Supabase.

    Args:
        city: City name (san_francisco, new_york, seattle)
        material_type: Type of material (plastics, metals, organics)

    Returns:
        Dict with rules or None if not found
    """
    try:
        response = supabase.from_("municipal_rules") \
            .select("*") \
            .eq("city", city) \
            .eq("material_type", material_type) \
            .single() \
            .execute()

        if response.data:
            return response.data
        return None
    except Exception as e:
        # Log error but don't crash - return None for fallback
        print(f"Supabase query error for {city}/{material_type}: {e}")
        return None


async def get_material_catalog(material_type: str, polymer_code: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetch material catalog entries from Supabase.

    Args:
        material_type: Type of material (plastics, metals, organics)
        polymer_code: Optional polymer code filter (1, 2, 4, 5, 6, 7)

    Returns:
        List of material catalog entries
    """
    try:
        query = supabase.from_("material_catalog") \
            .select("*") \
            .eq("material_type", material_type)

        if polymer_code:
            query = query.eq("polymer_code", polymer_code)

        response = query.execute()

        if response.data:
            return response.data
        return []
    except Exception as e:
        print(f"Supabase catalog query error: {e}")
        return []


async def submit_feedback(feedback_data: Dict[str, Any]) -> bool:
    """Submit user feedback to Supabase.

    Args:
        feedback_data: Dict with feedback fields (city, material_type, polymer_code,
                       user_correction, source_image, etc.)

    Returns:
        True if successfully stored, False otherwise
    """
    try:
        # Ensure created_at is set
        if "created_at" not in feedback_data:
            feedback_data["created_at"] = datetime.utcnow().isoformat()

        response = supabase.from_("user_feedback") \
            .insert(feedback_data) \
            .execute()

        if response.data:
            return True
        return False
    except Exception as e:
        print(f"Supabase feedback insert error: {e}")
        return False


async def search_municipal_rules_semantic(query: str, city: str,
                                          material_type: str = None) -> List[Dict[str, Any]]:
    """Semantic search municipal rules using pgvector.

    Args:
        query: Natural language search query
        city: City name for filtering
        material_type: Optional material type filter

    Returns:
        List of matching rule documents
    """
    try:
        # Build the search query
        search_query = {"query": query, "city": city}
        if material_type:
            search_query["material_type"] = material_type

        # Use Supabase's built-in search or pgvector similarity
        response = supabase.rpc("search_municipal_rules", search_query).execute()

        if response.data:
            return response.data
        return []
    except Exception as e:
        print(f"Supabase semantic search error: {e}")
        # Fallback: return empty list, caller can use basic queries
        return []


async def get_all_cities() -> List[str]:
    """Fetch all supported cities from Supabase.

    Returns:
        List of city names
    """
    try:
        response = supabase.from_("municipal_rules") \
            .select("city") \
            .distinct() \
            .execute()

        if response.data:
            return list(set([r["city"] for r in response.data]))
        # Fallback to hardcoded list if DB is empty
        return ["san_francisco", "new_york", "seattle"]
    except Exception as e:
        print(f"Supabase cities query error: {e}")
        return ["san_francisco", "new_york", "seattle"]


async def health_check() -> Dict[str, Any]:
    """Check Supabase connection health.

    Returns:
        Dict with status and connection info
    """
    try:
        response = supabase.from_("municipal_rules") \
            .select("count", count="exact") \
            .execute()

        return {
            "status": "healthy",
            "total_rules": response.count or 0,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
