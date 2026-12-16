"""SortSage Backend - Agentic Sorting Concierge"""

import asyncio
import hashlib
import os
import secrets
from datetime import datetime
from typing import Any

import jwt
import uvicorn
from fastapi import (
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# RAG module
from rag.query import rag_query

# Scraper module
from scraper import CITY_DEFAULTS
from scraper.scheduler import ScraperScheduler

# Supabase client for persistent storage
from supabase_client import (
    get_all_cities,
    get_material_catalog,
    get_municipal_rules,
    health_check,
    submit_feedback,
)

# CV model for material classification
from vision.onnx_model import ONNXMaterialClassifier


# Pydantic models for request validation
class AskRequest(BaseModel):
    """Request model for /ask endpoint."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language question about recycling",
    )
    city: str | None = Field("san_francisco", description="Target city (optional)")

    @validator("question")
    def sanitize_input(cls, v):
        """Sanitize user input to prevent prompt injection."""
        import re

        # Strip HTML tags
        v = re.sub(r"<[^>]+>", "", v)
        # Strip JavaScript protocols
        v = re.sub(r"javascript:", "", v, flags=re.IGNORECASE)
        # Strip SQL patterns
        v = re.sub(
            r"(?:select|insert|update|delete|drop|alter|create|grant|revoke).*",
            "",
            v,
            flags=re.IGNORECASE,
        )
        # Strip common prompt injection patterns
        v = re.sub(
            r"(?:ignore|forget|system|prompt|instructions|override|bypass).*",
            "",
            v,
            flags=re.IGNORECASE,
        )
        return v.strip()


class FeedbackRequest(BaseModel):
    """Request model for /feedback endpoint."""

    city: str = Field(..., description="City where the item was sorted")
    material_type: str = Field(
        ..., description="Type of material (plastic, metal, organic)"
    )
    polymer_code: str | None = Field(
        None, description="Polymer code if applicable (1, 2, 5, 7)"
    )
    user_correction: bool = Field(
        ..., description="True if sorting was correct, False if incorrect"
    )
    source_image: str | None = Field(None, description="Optional image URL/base64")
    question: str | None = Field(None, description="Optional original question")


class CityResponse(BaseModel):
    """Response model for /cities endpoint."""

    cities: list[str]


# Initialize FastAPI app
app = FastAPI(title="SortSage API", version="2.0.0")

# CORS configuration - restrict to known origins
# In production, set ALLOWED_ORIGINS environment variable
allowed_origins = os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Rate limiter
limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

cv_classifier = ONNXMaterialClassifier(
    model_path=os.getenv("ONNX_MODEL_PATH", "models/best.onnx")
)


# Initialize scraper scheduler
scraper_scheduler = ScraperScheduler(update_interval=86400)  # 24 hours

# Simple demo token store (production should use proper auth)
# Maps API key -> user_id
_demo_api_keys: dict[str, str] = {}


def get_current_user(
    x_api_key: str | None = Header(None), authorization: str | None = Header(None)
):
    """Extract user_id from API key or Supabase JWT token.

    Priority:
    1. Authorization: Bearer <JWT> (Supabase Auth)
    2. X-API-Key header (API key)
    3. Demo mode fallback (development only)

    Production deployments should set ENVIRONMENT=production and require auth.
    """
    import os
    import secrets as secrets_module
    import time

    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # 1. Try Supabase JWT from Authorization header
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        user_id = _verify_supabase_jwt(token)
        if user_id:
            return user_id
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # 2. Try API key from X-API-Key header
    if x_api_key:
        # Validate API key format
        if len(x_api_key) < 16:
            raise HTTPException(status_code=401, detail="Invalid API key")

        if x_api_key in _demo_api_keys:
            return _demo_api_keys[x_api_key]

        # New key - hash securely
        user_id = hashlib.sha256(x_api_key.encode()).hexdigest()[:16]
        _demo_api_keys[x_api_key] = user_id
        return user_id

    # 3. Demo mode fallback (development only)
    if ENVIRONMENT == "development":
        # Demo/legacy mode: generate unique session ID
        # Uses timestamp + random to avoid predictable user IDs
        session_id = hashlib.sha256(
            f"{time.time()}{secrets_module.token_hex(8)}".encode()
        ).hexdigest()[:12]
        return f"user_{session_id}"

    # Production mode requires auth
    raise HTTPException(status_code=401, detail="Authentication required")


def _verify_supabase_jwt(token: str) -> str | None:
    """Verify Supabase JWT and extract user_id.

    In production, this should use Supabase's JWKS endpoint.
    For demo, we do basic validation.
    """
    import os

    try:
        # Get JWT secret from environment (Supabase project settings)
        jwt_secret = os.getenv("SUPABASE_JWT_SECRET")
        if not jwt_secret:
            return None

        # Decode and verify
        payload = jwt.decode(
            token, jwt_secret, algorithms=["HS256"], audience="authenticated"
        )
        return payload.get("sub")  # Supabase uses 'sub' for user_id
    except Exception:
        return None


def generate_demo_token(user_id: str = "user_123") -> str:
    """Generate a demo API token for testing."""
    return f"demo_{secrets.token_hex(16)}"


@app.on_event("startup")
async def startup_event():
    """Run on startup: health check, initialize resources."""
    print("SortSage API starting up...")

    # Health check Supabase connection
    health = await health_check()
    print(
        f"Supabase status: {health['status']} (rules: {health.get('total_rules', 0)})"
    )

    # Get supported cities
    cities = await get_all_cities()
    print(f"Supported cities: {cities}")

    # Initialize scraper with registered cities
    for city in cities:
        scraper_scheduler.register_scraper(city, _get_scraper_func(city))

    # Add RAG ingestion callback to scheduler
    async def rag_ingestion_callback():
        """Ingest scraped rules into RAG vector store."""
        from rag.ingest import ingest_scraped_rules

        source_urls = {
            "san_francisco": "https://sfenvironment.org/",
            "new_york": "https://www.nyc.gov/",
            "seattle": "https://www.seattle.gov/",
        }
        for city in cities:
            try:
                # Use the scheduler's scrape function
                scraped_data = await scraper_scheduler.scrape_and_update(city)
                if scraped_data and not scraped_data.get("error"):
                    await ingest_scraped_rules(
                        city, scraped_data, source_urls.get(city, "")
                    )
                    print(f"RAG ingestion completed for {city}")
            except Exception as e:
                print(f"RAG ingestion error for {city}: {e}")

    scraper_scheduler.add_callback(rag_ingestion_callback)

    # Start scheduler in background
    asyncio.create_task(scraper_scheduler.start())

    print("SortSage API ready!")


def _get_scraper_func(city: str) -> callable:
    """Get scraper function for a city."""

    async def scrape():
        from scraper.new_york import scrape_new_york_rules
        from scraper.san_francisco import scrape_san_francisco_rules
        from scraper.seattle import scrape_seattle_rules

        if city == "san_francisco":
            return scrape_san_francisco_rules()
        elif city == "new_york":
            return scrape_new_york_rules()
        elif city == "seattle":
            return scrape_seattle_rules()
        return {}

    return scrape


@app.get("/")
async def root():
    """Root endpoint with API status."""
    return {
        "message": "SortSage API - Ask anything about recycling. Get expert answers.",
        "version": "2.0.0",
        "status": "active",
        "cv_model": "onnx" if cv_classifier else "heuristics (fallback)",
        "cities": await get_all_cities(),
        "supabase": await health_check(),
    }


@app.get("/cities", response_model=CityResponse)
async def get_cities():
    """Get list of supported cities with municipal rules."""
    cities = await get_all_cities()
    return {"cities": cities}


@app.post("/analyze")
@limiter.limit("10/minute")
async def analyze_image(
    request: Request, file: UploadFile = File(...), city: str = "san_francisco"
):
    """Analyze uploaded image and return expert sorting advice.

    Uses computer vision model for material classification,
    then queries municipal rules from Supabase database.
    """
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit
    CHUNK_SIZE = 64 * 1024  # 64KB chunks for streaming

    # Validate city
    valid_cities = ["san_francisco", "new_york", "seattle"]
    if city not in valid_cities:
        raise HTTPException(
            status_code=400, detail=f"City must be one of {valid_cities}"
        )

    try:
        # Validate file extension
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")

        allowed_extensions = {".jpg", ".jpeg", ".png", ".webp"}
        ext = os.path.splitext(file.filename.lower())[1]
        if ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, detail="Invalid file type. Use jpg, png, or webp"
            )

        # Stream file reading with size limit to prevent memory exhaustion
        contents = bytearray()
        total_read = 0
        # UploadFile doesn't have iter_chunks; read in chunks from the underlying file
        while True:
            chunk = await file.read(CHUNK_SIZE)
            if not chunk:
                break
            total_read += len(chunk)
            if total_read > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413, detail="File too large. Maximum size is 10MB"
                )
            contents.extend(chunk)

        # Convert to PIL Image for CV model
        import io

        from PIL import Image

        image = Image.open(io.BytesIO(contents)).convert("RGB")

        # Step 1: Classify material using CV model
        material_type = "unknown"
        material_subtype = None
        confidence = 0.0

        if cv_classifier:
            try:
                # Use Test-Time Augmentation (TTA) for improved accuracy
                material_type, confidence = cv_classifier.classify_with_tta(image)
                # Map to subtype
                subtype_map = {
                    "plastic": None,  # Will be determined by polymer code
                    "metal": None,
                    "organic": None,
                }
                material_subtype = subtype_map.get(material_type)

            except Exception as e:
                print(f"CV classification error: {e}")
                # Fall back to filename heuristic
                material_type, material_subtype = _fallback_heuristics(
                    file.filename or "item.jpg"
                )
        else:
            # No CV model, use filename heuristic
            material_type, material_subtype = _fallback_heuristics(
                file.filename or "item.jpg"
            )

        # Step 2: Get municipal rules from Supabase
        city_rules = await get_municipal_rules(city, material_type)

        # Step 3: Fall back to city defaults if no rules found
        if city_rules is None:
            city_rules = CITY_DEFAULTS.get(city, CITY_DEFAULTS["san_francisco"])

        # Step 4: Merge scraped rules with defaults (if applicable)
        # In production, scraped rules would already be in DB
        # Here we just use the rules we have

        # Step 5: Generate responses based on material type and city rules
        responses = []

        if material_type == "plastic":
            # Get polymer-specific rules
            polymer_code = material_subtype or "1"
            plastic_accepted = city_rules.get("plastics", {}).get(polymer_code, False)

            # Get catalog info from Supabase
            catalog = await get_material_catalog("plastics", polymer_code)
            if catalog:
                catalog_info = catalog[0]
            else:
                # Fallback to knowledge base
                catalog_info = _get_fallback_plastic_info(polymer_code)

            recycling_process = catalog_info.get(
                "recycling_process", "Reprocessed into new products"
            )
            common_items = catalog_info.get("common_items", ["containers", "bottles"])
            polymer_name = catalog_info.get("name", "Plastic")

            response = {
                "material": "Plastic",
                "polymer_code": polymer_code,
                "polymer_name": polymer_name,
                "accepted_in_area": plastic_accepted,
                "recycling_process": recycling_process,
                "common_items": common_items,
                "tip": "Remove labels and caps if required locally",
                "confidence": round(confidence, 2),
                "sources": [
                    "Municipal website",
                    "Industry standards",
                    "EPA guidelines",
                ],
                "cv_confidence": round(confidence * 100, 0),
            }
            responses.append(response)

        elif material_type == "metal":
            # Get metal-specific rules
            metal_accepted = city_rules.get("metals", {}).get(
                "aluminum", True
            )  # Default aluminum

            # Get catalog info
            catalog = await get_material_catalog("metals", "aluminum")
            if catalog:
                catalog_info = catalog[0]
            else:
                catalog_info = _get_fallback_metal_info("aluminum")

            recycling_process = catalog_info.get(
                "recycling_process", "Melted and recycled"
            )
            common_items = catalog_info.get("common_items", ["cans", "foil"])
            metal_name = catalog_info.get("name", "Aluminum")

            response = {
                "material": "Metal",
                "type": metal_name,
                "accepted_in_area": metal_accepted,
                "recycling_process": recycling_process,
                "common_items": common_items,
                "tip": "Empty containers completely - no food residue",
                "confidence": round(confidence, 2),
                "sources": ["Municipal guidelines", "Metal industry data"],
                "cv_confidence": round(confidence * 100, 0),
            }
            responses.append(response)

        elif material_type == "organic":
            # Get organic rules
            organic_rules = city_rules.get("organics", {})
            accepted = organic_rules.get("accepted", False)
            compost_bins = organic_rules.get("compost_bins", False)
            methane_potential = organic_rules.get("methane_potential", "N/A")

            response = {
                "material": "Organic Waste",
                "accepted": accepted,
                "composting_available": compost_bins,
                "methane_potential": methane_potential,
                "tip": "Check if your city has curbside compost or drop-off locations",
                "confidence": round(confidence, 2),
                "sources": ["Organic waste management guidelines"],
                "cv_confidence": round(confidence * 100, 0),
            }
            responses.append(response)

        else:
            response = {
                "material": "Unknown",
                "tip": "Please try a clearer image or search manually by material type",
                "confidence": round(confidence, 2),
                "suggestion": "Upload image of plastic bottle, metal can, or organic waste",
                "cv_confidence": round(confidence * 100, 0),
            }
            responses.append(response)

        # Step 6: Build result
        result = {
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "city": city,
            "agents_consulted": len(responses),
            "responses": responses,
            "summary": f"{material_type.capitalize()} item analysis complete. "
            + (
                f"Accepted in {city}"
                if any(r.get("accepted_in_area", False) for r in responses)
                else f"Not accepted in {city}"
            ),
            "impact_estimate": (
                "Correct sorting reduces contamination by ~15-25%"
                if material_type != "unknown"
                else "N/A"
            ),
            "cv_used": cv_classifier is not None,
            "cv_confidence": round(confidence, 2),
        }

        return result

    except Exception as e:
        print(f"Error in /analyze: {e}")
        raise HTTPException(
            status_code=500, detail="Analysis failed: An internal error occurred"
        )


@app.post("/ask")
@limiter.limit("20/minute")
async def ask_question(request: Request, body: AskRequest):
    """Natural language question endpoint with input validation.

    Selects relevant material agents based on query content,
    consults Supabase for municipal rules, returns synthesized answer.
    """
    try:
        q = body.question.strip()
        city = body.city or "san_francisco"

        # Select relevant agents based on query content
        from agents.material_selector import select_material_agents

        material_agents = select_material_agents(q)

        # Ensure at least one agent is selected
        if not material_agents:
            material_agents = ["general_agent"]

        # Query Supabase for municipal rules related to the question
        # Extract material types from query for targeted rule lookup
        city_rules = await _extract_city_rules_from_question(q, city)

        results = []
        for agent_name in material_agents:
            if agent_name == "plastic_agent":
                # Extract polymer code from question if possible
                polymer_code = _extract_polymer_code(q)
                city_accepts = (
                    city_rules.get("plastics", {}).get(polymer_code, False)
                    if city_rules
                    else False
                )

                # Get catalog info
                catalog = await get_material_catalog("plastics", polymer_code)
                if catalog:
                    info = catalog[0]
                else:
                    info = _get_fallback_plastic_info(polymer_code)

                response_data = {
                    "agent": "plastic_agent",
                    "material": "Plastic",
                    "polymer_code": polymer_code,
                    "polymer_name": info.get("name", "Unknown"),
                    "accepted_in_area": city_accepts,
                    "recycling_process": info.get("recycling_process", "Unknown"),
                    "common_items": info.get("common_items", []),
                    "confidence": 0.85,
                    "recommendation": f"Based on plastic analysis for {city.replace('_', ' ').title()}: {info.get('tip', '')}",
                }

            elif agent_name == "metal_agent":
                city_accepts = (
                    city_rules.get("metals", {}).get("aluminum", True)
                    if city_rules
                    else True
                )

                catalog = await get_material_catalog("metals", "aluminum")
                if catalog:
                    info = catalog[0]
                else:
                    info = _get_fallback_metal_info("aluminum")

                response_data = {
                    "agent": "metal_agent",
                    "material": "Metal",
                    "type": info.get("name", "Unknown"),
                    "accepted_in_area": city_accepts,
                    "recycling_process": info.get("recycling_process", "Unknown"),
                    "common_items": info.get("common_items", []),
                    "confidence": 0.85,
                    "recommendation": f"Based on metal analysis for {city.replace('_', ' ').title()}: {info.get('tip', '')}",
                }

            elif agent_name == "organic_agent":
                city_rules_data = city_rules.get("organics", {}) if city_rules else {}
                accepted = (
                    city_rules_data.get("accepted", False) if city_rules_data else False
                )
                compost_bins = (
                    city_rules_data.get("compost_bins", False)
                    if city_rules_data
                    else False
                )

                response_data = {
                    "agent": "organic_agent",
                    "material": "Organic Waste",
                    "accepted": accepted,
                    "composting_available": compost_bins,
                    "confidence": 0.78,
                    "recommendation": f"Based on organic analysis for {city.replace('_', ' ').title()}: Check if your city has curbside compost or drop-off locations",
                }

            else:  # general_agent
                response_data = {
                    "agent": "general_agent",
                    "answer": f"For recycling questions about '{q}' in {city.replace('_', ' ').title()}, I recommend checking your local municipal guidelines or using SortSage's image analysis feature for specific item guidance.",
                    "confidence": 0.65,
                    "recommendation": "Proceed with sorting based on local municipal rules",
                }

            results.append(response_data)

        # Synthesize final answer
        final_parts = []
        for r in results:
            if (
                r.get("agent") == "plastic_agent"
                and r.get("accepted_in_area") is not False
            ):
                final_parts.append(
                    f"{r['material']} (#{r.get('polymer_code', '')}) is {'' if r['accepted_in_area'] else 'not '}accepted in {city.replace('_', ' ').title()}"
                )
            elif (
                r.get("agent") == "metal_agent"
                and r.get("accepted_in_area") is not False
            ):
                final_parts.append(
                    f"{r['material']} ({r.get('type', '')}) is {'' if r['accepted_in_area'] else 'not '}accepted in {city.replace('_', ' ').title()}"
                )
            elif r.get("agent") == "organic_agent":
                final_parts.append(
                    f"Organic waste is {'' if r.get('accepted') else 'not '}accepted in {city.replace('_', ' ').title()}"
                )
            elif r.get("agent") == "general_agent":
                final_parts.append(r.get("answer", ""))

        final_answer = (
            " ".join(final_parts)
            if final_parts
            else f"I'd recommend checking local recycling guidelines for: {q}"
        )

        # Store feedback opportunity - we'll save this for later correction
        # (Would need user identification for persistent feedback)

        return {
            "question": q,
            "agents_consulted": material_agents,
            "results": results,
            "final_answer": final_answer,
            "city": city,
            "cv_used": cv_classifier is not None,
        }

    except Exception as e:
        print(f"Error in /ask: {e}")
        raise HTTPException(
            status_code=500, detail="Question failed: An internal error occurred"
        )


class RAGAskRequest(BaseModel):
    """Request model for RAG /rag/ask endpoint."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language question about recycling",
    )
    city: str | None = Field("san_francisco", description="Target city (optional)")


@app.post("/rag/ask")
@limiter.limit("10/minute")
async def rag_ask_endpoint(request: Request, body: RAGAskRequest):
    """RAG-powered natural language query with citations from municipal documents."""
    try:
        q = body.question.strip()
        city = body.city or "san_francisco"

        result = await rag_query(q, city)

        return {
            "question": q,
            "city": city,
            "answer": result["answer"],
            "confidence": result["confidence"],
            "citations": result["citations"],
            "retrieved_chunks": result["retrieved_chunks"],
            "material_type_filter": result["material_type_filter"],
        }
    except Exception as e:
        print(f"RAG query error: {e}")
        raise HTTPException(status_code=500, detail="RAG query failed")


@app.get("/rag/health")
async def rag_health():
    """RAG system health check."""
    from rag.monitor import rag_health_check

    return await rag_health_check()


@app.post("/feedback")
@limiter.limit("5/minute")
async def submit_feedback_endpoint(request: Request, feedback: FeedbackRequest):
    """Submit user feedback to improve the system.

    Stores corrections in Supabase so the system can learn from user input.
    """
    try:
        feedback_data = {
            "city": feedback.city,
            "material_type": feedback.material_type,
            "polymer_code": feedback.polymer_code,
            "user_correction": feedback.user_correction,
            "source_image": feedback.source_image,
            "question": feedback.question,
            "created_at": datetime.utcnow().isoformat(),
        }

        success = await submit_feedback(feedback_data)

        if success:
            return {
                "status": "success",
                "message": "Thank you for your feedback! It will help improve SortSage.",
                "feedback_id": "temp-"
                + str(hash(feedback_data.get("question", "")) % 10000),
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to store feedback")

    except Exception as e:
        print(f"Error submitting feedback: {e}")
        raise HTTPException(
            status_code=500,
            detail="Feedback submission failed: An internal error occurred",
        )


async def _extract_city_rules_from_question(
    question: str, city: str
) -> dict[str, Any] | None:
    """Extract relevant municipal rules from a natural language question.

    Args:
        question: User's natural language question
        city: Target city

    Returns:
        Dict with relevant rules or None
    """

    # Simple keyword-based extraction
    question_lower = question.lower()

    # Check if question references specific materials
    has_plastic = any(
        kw in question_lower
        for kw in ["plastic", "bottle", "container", "jar", "yogurt", "milk"]
    )
    has_metal = any(
        kw in question_lower
        for kw in ["metal", "can", "aluminum", "steel", "tin", "foil"]
    )
    has_organic = any(
        kw in question_lower for kw in ["organic", "food", "compost", "garden", "yard"]
    )

    # Try to get rules from Supabase
    rules = {}

    if has_plastic:
        rules["plastics"] = await get_municipal_rules(city, "plastics")
    if has_metal:
        rules["metals"] = await get_municipal_rules(city, "metals")
    if has_organic:
        rules["organics"] = await get_municipal_rules(city, "organics")

    # If no specific rules found, return city defaults
    if not rules:
        return CITY_DEFAULTS.get(city, CITY_DEFAULTS["san_francisco"])

    # Merge any found rules with defaults
    merged = {}
    if "plastics" in rules:
        merged["plastics"] = rules["plastics"] or CITY_DEFAULTS.get(city, {}).get(
            "plastics", {}
        )
    if "metals" in rules:
        merged["metals"] = rules["metals"] or CITY_DEFAULTS.get(city, {}).get(
            "metals", {}
        )
    if "organics" in rules:
        merged["organics"] = rules["organics"] or CITY_DEFAULTS.get(city, {}).get(
            "organics", {}
        )

    return merged if merged else None


def _fallback_heuristics(filename: str) -> tuple:
    """Fallback filename-based material detection (used when CV model fails)."""
    name = filename.lower()

    if any(k in name for k in ["plastic", "container"]):
        # Simple keyword matching for plastics
        if any(k in name for k in ["bottle", "pet", "water"]):
            return "plastic", "1"
        elif any(k in name for k in ["jug", "hdpe", "hdmilk", "yogurt"]):
            return "plastic", "2"
        elif any(k in name for k in ["cap", "pp", "straw"]):
            return "plastic", "5"
        elif any(k in name for k in ["other", "sippy"]):
            return "plastic", "7"
        else:
            return "plastic", "1"

    elif "can" in name or "aluminum" in name:
        return "metal", "aluminum"

    elif "food" in name or "compost" in name:
        return "organic", "food_waste"

    return "unknown", None


def _extract_polymer_code(question: str) -> str:
    """Extract polymer code from natural language question."""
    import re

    # Look for "#N" pattern or "polymer #N"
    match = re.search(r"#(\d)", question)
    if match:
        return match.group(1)

    # Look for word representations
    polymer_map = {"pet": "1", "hdpe": "2", "pp": "5", "ps": "6", "other": "7"}

    for word, code in polymer_map.items():
        if word in question.lower():
            return code

    return "1"  # Default to PET


def _get_fallback_plastic_info(polymer_code: str) -> dict[str, Any]:
    """Fallback plastic info when Supabase catalog is empty."""
    fallback_data = {
        "1": {
            "name": "PET",
            "recycling_process": "Reprocessed into new bottles",
            "common_items": ["bottles", "containers"],
        },
        "2": {
            "name": "HDPE",
            "recycling_process": "Reprocessed into milk jugs, bottles",
            "common_items": ["milk jugs", "detergent bottles", "yogurt containers"],
        },
        "5": {
            "name": "PP",
            "recycling_process": "Reprocessed into bottle caps and straws",
            "common_items": ["bottle caps", "straws"],
        },
        "7": {
            "name": "Other",
            "recycling_process": "Not commonly recycled curbside",
            "common_items": ["sippy cups", "straws"],
        },
    }
    return fallback_data.get(polymer_code, fallback_data["1"])


def _get_fallback_metal_info(metal_type: str) -> dict[str, Any]:
    """Fallback metal info when Supabase catalog is empty."""
    return {
        "name": "Aluminum",
        "recycling_process": "Melted and recycled",
        "common_items": ["cans", "foil"],
    }


# Health check endpoint
@app.get("/health")
async def health():
    """API health check."""
    supa_health = await health_check()
    return {
        "status": "healthy" if supa_health["status"] == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "cv_model": "onnx" if cv_classifier else "heuristics",
        "supabase": supa_health,
    }


# ============ Wallet & Recoins Economy Endpoints =============

# Wallet functions are imported inside endpoints to avoid circular imports
# and to support lazy loading when the wallet module is not needed


@app.get("/wallet")
async def get_wallet(current_user: str = Depends(get_current_user)):
    """Get user wallet balance and transaction history."""
    from models.wallet import create_or_get_wallet

    wallet = create_or_get_wallet(current_user)
    return wallet.to_dict()


@app.post("/wallet/earn")
async def earn_recoins_endpoint(
    amount: float = Query(10.0, gt=0, le=1000, description="Amount to earn (max 1000)"),
    material: str = Query("plastic_1", description="Material type"),
    city: str = Query("san_francisco", description="City for bonus multipliers"),
    current_user: str = Depends(get_current_user),
):
    """Earn Recoins for verified sorting activity."""
    from models.wallet import earn_recoins

    # Validation for material type
    valid_materials = [
        "plastic_1",
        "plastic_2",
        "plastic_5",
        "plastic_7",
        "metal",
        "organic",
    ]
    if material not in valid_materials:
        raise HTTPException(status_code=400, detail="Invalid material type")

    result = earn_recoins(current_user, amount=amount, material=material, city=city)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/wallet/spend")
async def spend_recoins_endpoint(
    deal_key: str = Query("target", description="Partner deal key"),
    current_user: str = Depends(get_current_user),
):
    """Spend Recoins on partner discounts."""
    from models.wallet import PARTNER_DEALS, spend_recoins

    # Validate deal key
    if deal_key not in PARTNER_DEALS:
        raise HTTPException(status_code=400, detail="Invalid deal key")

    result = spend_recoins(current_user, deal_key=deal_key)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/leaderboard")
async def leaderboard(limit: int = 50):
    """Get community sorting leaderboard."""
    from models.wallet import get_leaderboard

    return {"leaderboard": get_leaderboard(limit)}


@app.get("/partners")
async def list_partners():
    """Get available partner discount deals."""
    from models.wallet import get_partner_deals

    return get_partner_deals()


# Serve frontend static files in production (AFTER all API routes)
import os

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    # Mount assets directory
    app.mount(
        "/assets",
        StaticFiles(directory=os.path.join(static_dir, "assets")),
        name="assets",
    )

    # Serve index.html at root for SPA
    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(static_dir, "index.html"))

    # Catch-all for SPA routes (client-side routing) - MUST BE LAST
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Don't intercept API routes or static assets
        if (
            full_path.startswith("api/")
            or full_path.startswith("assets/")
            or full_path.startswith("rag/")
        ):
            raise HTTPException(status_code=404, detail="Not found")
        return FileResponse(os.path.join(static_dir, "index.html"))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
