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
from fastapi.websockets import WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import time
from pydantic import BaseModel, Field, ValidationError, validator
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# Startup time for uptime tracking
STARTUP_TIME = time.time()

# RAG module
from rag.query import rag_query
from rag.monitor import rag_health_check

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
from ws_manager import ConnectionManager, create_websocket_endpoint

# CV model for material classification
from vision.onnx_model import ONNXMaterialClassifier

# Auth module
from auth import router as auth_router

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

# Register auth router
app.include_router(auth_router)

# WebSocket connection manager and endpoint
ws_manager = ConnectionManager()
app.add_api_websocket_route("/ws/{user_id}", create_websocket_endpoint(ws_manager), name="ws")

# Rate limiter
limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# JWKS cache for Supabase public keys
_jwks_cache: dict | None = None
_jwks_fetched_at: float = 0
_JWKS_TTL = 3600  # 1 hour cache


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log request path, method, duration, and mask sensitive data."""
    start_time = time.time()
    path = request.url.path
    method = request.method

    # Mask sensitive headers
    sensitive_headers = {"authorization", "x-api-key", "password"}
    headers = {k: v for k, v in request.headers.items() if k.lower() not in sensitive_headers}

    response = await call_next(request)
    duration = time.time() - start_time

    print(f"[{datetime.utcnow().isoformat()}] {method} {path} {response.status_code} ({duration*1000:.1f}ms)")
    return response


# Exception handlers for structured error responses
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Structured HTTPException response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "status_code": exc.status_code,
            "message": exc.detail if isinstance(exc.detail, str) else "An error occurred",
            "error_type": "http_error",
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    """422 validation error with field-specific messages."""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "status_code": 422,
            "message": "Validation failed",
            "errors": errors,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """500 handler with friendly message and logging."""
    print(f"500 error for {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "status_code": 500,
            "message": "Something went wrong. The team has been notified.",
            "error_type": "internal_error",
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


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

    In production, uses Supabase's JWKS endpoint for RS256 verification.
    HS256 tokens are rejected in production mode.

    In development, allows HS256 verification with SUPABASE_JWT_SECRET.
    """
    import os
    import time

    import httpx
    from jwt import PyJWK

    try:
        # Get environment
        environment = os.getenv("ENVIRONMENT", "development")
        supabase_url = os.getenv("SUPABASE_URL")

        # In production, require JWKS/RS256
        if environment == "production":
            if not supabase_url:
                return None

            # JWKS cache
            global _jwks_cache, _jwks_fetched_at
            now = time.time()
            if _jwks_cache is None or (now - _jwks_fetched_at) > _JWKS_TTL:
                jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/jwks"
                try:
                    response = httpx.get(jwks_url, timeout=10.0)
                    response.raise_for_status()
                    _jwks_cache = response.json()
                    _jwks_fetched_at = now
                except Exception:
                    return None

            jwks = _jwks_cache or {}
            if not jwks.get("keys"):
                return None

            # Find matching key by kid
            unverified_header = jwt.get_unverified_header(token)
            kid = unverified_header.get("kid")
            if not kid:
                return None

            matching_key = None
            for key in jwks["keys"]:
                if key.get("kid") == kid:
                    matching_key = key
                    break

            if not matching_key:
                return None

            # Verify with RS256 using the JWK
            public_key = PyJWK(matching_key).key
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                audience="authenticated",
                options={"verify_exp": True},
            )
            return payload.get("sub")

        # Development mode: allow HS256 with secret
        jwt_secret = os.getenv("SUPABASE_JWT_SECRET")
        if not jwt_secret:
            return None

        payload = jwt.decode(
            token, jwt_secret, algorithms=["HS256"], audience="authenticated"
        )
        return payload.get("sub")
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
                f"Correct sorting reduces contamination by ~15-25% "
                f"and prevents approximately 127 kg CO2/year per user. "
                f"With {city.replace('_', ' ').title()} municipal rules, "
                f"proper sorting diverts ~{_calculate_diversion_estimate(city)} kg recyclables/year."
                if material_type != "unknown"
                else "N/A"
            ),
            "cv_used": cv_classifier is not None,
            "cv_confidence": round(confidence, 2),
        }

        return result

    except HTTPException:
        # Re-raise validation errors (400, 413) as-is
        raise
    except Exception as e:
        print(f"Error in /analyze: {e}")
        raise HTTPException(
            status_code=500, detail="Analysis failed: An internal error occurred"
        )


def _calculate_diversion_estimate(city: str) -> int:
    """Estimate kg of recyclables diverted per year per user based on city."""
    # Based on EPA data: average American generates ~4.9 lbs waste/day
    # ~30% is recyclable, proper sorting diverts 15-25%
    # kg conversion: 1 lb = 0.453 kg
    base_kg_per_year = 4.9 * 365 * 0.3 * 0.453  # ~241 kg total recyclable potential
    city_diversion = {
        "san_francisco": 0.25,   # 25% diversion rate
        "new_york": 0.20,        # 20% diversion rate
        "seattle": 0.22,         # 22% diversion rate
    }
    city_factor = city_diversion.get(city, 0.20)
    return int(base_kg_per_year * city_factor)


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
    """API health check with full subsystem status."""
    supa_health = await health_check()
    rag_health = await rag_health_check()

    # Calculate uptime
    uptime_seconds = time.time() - STARTUP_TIME
    uptime_minutes = int(uptime_seconds / 60)
    uptime_hours = int(uptime_minutes / 60)
    uptime_days = int(uptime_hours / 24)

    all_healthy = (
        supa_health["status"] == "healthy" and
        rag_health.get("status", "unknown") in ["healthy", "available"] and
        cv_classifier is not None
    )

    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0",
        "uptime": {
            "seconds": uptime_seconds,
            "minutes": uptime_minutes,
            "hours": uptime_hours,
            "days": uptime_days,
            "human": f"{uptime_days}d {uptime_hours%24}h {uptime_minutes%60}m"
        },
        "dependencies": {
            "supabase": supa_health,
            "rag": rag_health,
        },
        "cv_model": {
            "status": "available" if cv_classifier else "unavailable",
            "type": "onnx" if cv_classifier else "heuristics",
            "model_path": os.getenv("ONNX_MODEL_PATH", "models/best.onnx") if cv_classifier else None
        },
        "supported_cities": await get_all_cities(),
        "features": {
            "image_analysis": cv_classifier is not None,
            "rag": rag_health.get("status") == "healthy",
            "scraper_scheduler": "active"
        }
    }


# ============ Wallet & Recoins Economy Endpoints =============

# Wallet functions are imported inside endpoints to avoid circular imports
# and to support lazy loading when the wallet module is not needed


@app.get("/wallet")
async def get_wallet(current_user: str = Depends(get_current_user)):
    """Get user wallet balance and transaction history."""
    from models.wallet import get_wallet

    wallet = await get_wallet(current_user)
    return wallet


# Referral Endpoints
@app.post("/referral/generate")
async def referral_generate(current_user: str = Depends(get_current_user)):
    """Generate a unique referral code for the authenticated user."""
    from models.wallet import generate_referral_code
    from supabase import create_client

    # Import supabase client properly
    from supabase_client import supabase

    code = await generate_referral_code(current_user)
    return {"referral_code": code}


@app.post("/referral/claim")
async def referral_claim(
    code: str = Query(..., description="Referral code to claim"),
    current_user: str = Depends(get_current_user)
):
    """Claim a referral bonus by providing a referral code."""
    from models.wallet import claim_referral
    from supabase_client import supabase

    # Extract referrer_id from the referral code
    code_data = supabase.from_("referral_codes").select("user_id").eq("code", code).single().execute()
    if not code_data.data:
        return {"error": "Invalid referral code"}

    referrer_id = code_data.data.get("user_id")
    if referrer_id == current_user:
        return {"error": "Cannot claim your own referral code"}

    result = await claim_referral(referrer_id, current_user)
    if "error" in result:
        return {"error": result["error"]}
    return {"status": "success", **result}


@app.get("/referral/stats")
async def referral_stats(
    current_user: str = Depends(get_current_user)
):
    """Get referral statistics for the authenticated user."""
    from models.wallet import get_referral_stats

    stats = await get_referral_stats(current_user)
    return stats


@app.post("/wallet/earn")
async def earn_recoins_endpoint(
    amount: float = Query(10.0, gt=0, le=1000, description="Amount to earn (max 1000)"),
    material: str = Query("plastic_1", description="Material type"),
    city: str = Query("san_francisco", description="City for bonus multipliers"),
    current_user: str = Depends(get_current_user),
):
    """Earn Recoins for verified sorting activity."""
    from models.wallet import earn_recoins
    from ws_manager import emit_wallet_update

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

    result = await earn_recoins(current_user, amount=amount, material=material, city=city)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    # Emit WebSocket event to connected clients
    import asyncio
    asyncio.create_task(
        emit_wallet_update(
            current_user,
            result.get("new_balance", 0),
            result.get("transaction")
        )
    )

    return result


@app.post("/wallet/spend")
async def spend_recoins_endpoint(
    deal_key: str = Query("target", description="Partner deal key"),
    current_user: str = Depends(get_current_user),
):
    """Spend Recoins on partner discounts."""
    from models.wallet import PARTNER_DEALS, spend_recoins
    from ws_manager import emit_wallet_update
    import asyncio

    # Validate deal key
    if deal_key not in PARTNER_DEALS:
        raise HTTPException(status_code=400, detail="Invalid deal key")

    result = await spend_recoins(current_user, deal_key=deal_key)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    # Emit WebSocket event to connected clients
    asyncio.create_task(
        emit_wallet_update(
            current_user,
            result.get("new_balance", 0),
            result.get("transaction")
        )
    )

    return result


@app.get("/leaderboard")
async def leaderboard(limit: int = 50):
    """Get community sorting leaderboard."""
    from models.wallet import get_leaderboard
    from ws_manager import emit_leaderboard_update
    import asyncio

    result = await get_leaderboard(limit)

    # Broadcast leaderboard update to all connected viewers
    asyncio.create_task(
        emit_leaderboard_update()
    )

    return {"leaderboard": result}


@app.get("/partners")
async def list_partners():
    """Get available partner discount deals."""
    from models.wallet import get_partner_deals

    return get_partner_deals()


# ============ Marketplace Endpoints =============

class MarketplaceListingCreate(BaseModel):
    """Request model for creating a marketplace listing."""
    material_type: str = Field(..., min_length=1, max_length=50, description="Material type (plastic_1, metal, organic, etc.)")
    quantity_kg: float = Field(..., gt=0, description="Quantity in kilograms")
    price_per_kg: float = Field(..., ge=0, description="Price per kilogram in dollars")
    location_city: str | None = Field(None, description="City location")
    location_lat: float | None = Field(None, description="Latitude")
    location_lng: float | None = Field(None, description="Longitude")
    description: str | None = Field(None, max_length=1000, description="Item description")
    images: list[str] = Field(default_factory=list, description="List of image URLs")


class MarketplaceListingResponse(BaseModel):
    """Response model for marketplace listing."""
    id: str
    seller_id: str
    material_type: str
    quantity_kg: float
    price_per_kg: float
    location_city: str | None
    location_lat: float | None
    location_lng: float | None
    description: str | None
    images: list[str]
    status: str
    created_at: str
    updated_at: str


class MarketplaceOrderCreate(BaseModel):
    """Request model for creating a marketplace order."""
    listing_id: str = Field(..., description="ID of the listing to purchase from")
    quantity_kg: float = Field(..., gt=0, description="Quantity to purchase in kilograms")


class MarketplaceOrderResponse(BaseModel):
    """Response model for marketplace order."""
    id: str
    listing_id: str
    buyer_id: str
    seller_id: str
    quantity_kg: float
    total_price: float
    platform_fee: float
    seller_earnings: float
    status: str
    created_at: str


class MarketplaceSearchParams(BaseModel):
    """Parameters for searching marketplace listings."""
    material_type: str | None = Field(None, description="Filter by material type")
    city: str | None = Field(None, description="Filter by city")
    min_price: float | None = Field(None, ge=0, description="Minimum price per kg")
    max_price: float | None = Field(None, ge=0, description="Maximum price per kg")
    limit: int = Field(20, gt=0, le=100, description="Maximum results to return")
    offset: int = Field(0, ge=0, description="Number of results to skip")


@app.post("/marketplace/listings", response_model=MarketplaceListingResponse)
async def create_listing(
    body: MarketplaceListingCreate,
    current_user: str = Depends(get_current_user)
):
    """Create a new marketplace listing for recyclable materials."""
    from supabase import create_client
    from supabase_client import supabase

    try:
        listing_data = {
            "seller_id": current_user,
            "material_type": body.material_type,
            "quantity_kg": body.quantity_kg,
            "price_per_kg": body.price_per_kg,
            "location_city": body.location_city,
            "location_lat": body.location_lat,
            "location_lng": body.location_lng,
            "description": body.description,
            "images": body.images,
            "status": "active",
        }

        response = supabase.from_("listings").insert(listing_data).execute()

        if not response.data:
            raise HTTPException(status_code=400, detail="Failed to create listing")

        return MarketplaceListingResponse(**response.data[0])
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating listing: {e}")
        raise HTTPException(status_code=500, detail="Failed to create listing")


@app.get("/marketplace/listings", response_model=list[MarketplaceListingResponse])
async def list_listings(
    material_type: str | None = Query(None, description="Filter by material type"),
    city: str | None = Query(None, description="Filter by city"),
    min_price: float | None = Query(None, ge=0, description="Minimum price per kg"),
    max_price: float | None = Query(None, ge=0, description="Maximum price per kg"),
    limit: int = Query(20, gt=0, le=100),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user)
):
    """Search marketplace listings with optional filters."""
    from supabase_client import supabase

    try:
        # Build query with filters
        query = (
            supabase.from_("listings")
            .select("*")
            .eq("status", "active")
        )

        if material_type:
            query = query.eq("material_type", material_type)
        if city:
            query = query.eq("location_city", city)
        if min_price is not None:
            query = query.gte("price_per_kg", min_price)
        if max_price is not None:
            query = query.lte("price_per_kg", max_price)

        # Apply pagination
        query = query.order("created_at", desc=True).range(offset, offset + limit - 1)

        response = query.execute()

        if response.data:
            return [MarketplaceListingResponse(**item) for item in response.data]
        return []
    except Exception as e:
        print(f"Error listing marketplace: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch listings")


@app.get("/marketplace/listings/{listing_id}", response_model=MarketplaceListingResponse)
async def get_listing(listing_id: str, current_user: str = Depends(get_current_user)):
    """Get a specific marketplace listing by ID."""
    from supabase_client import supabase

    try:
        response = (
            supabase.from_("listings")
            .select("*")
            .eq("id", listing_id)
            .eq("status", "active")
            .single()
            .execute()
        )

        if not response.data:
            raise HTTPException(status_code=404, detail="Listing not found")

        return MarketplaceListingResponse(**response.data)
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting listing: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch listing")


@app.post("/marketplace/orders", response_model=MarketplaceOrderResponse)
async def create_order(
    body: MarketplaceOrderCreate,
    current_user: str = Depends(get_current_user)
):
    """Create a new order to purchase from a listing."""
    from supabase_client import supabase
    from datetime import datetime

    try:
        # Get the listing first
        listing_response = (
            supabase.from_("listings")
            .select("*")
            .eq("id", body.listing_id)
            .eq("status", "active")
            .single()
            .execute()
        )

        if not listing_response.data:
            raise HTTPException(status_code=404, detail="Listing not found or not active")

        listing = listing_response.data

        # Check if there's enough quantity
        available_qty = float(listing.get("quantity_kg", 0))
        if body.quantity_kg > available_qty:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient quantity. Available: {available_qty}kg"
            )

        # Calculate prices
        price_per_kg = float(listing.get("price_per_kg", 0))
        total_price = round(body.quantity_kg * price_per_kg, 2)
        platform_fee = round(total_price * 0.10, 2)  # 10% platform fee

        # Create the order
        order_data = {
            "listing_id": body.listing_id,
            "buyer_id": current_user,
            "seller_id": listing.get("seller_id"),
            "quantity_kg": body.quantity_kg,
            "total_price": total_price,
            "platform_fee": platform_fee,
            "status": "pending",
        }

        order_response = supabase.from_("orders").insert(order_data).execute()

        if not order_response.data:
            raise HTTPException(status_code=400, detail="Failed to create order")

        # Update listing quantity (reduce available quantity)
        new_quantity = available_qty - body.quantity_kg
        if new_quantity <= 0:
            # Mark as sold if quantity is exhausted
            supabase.from_("listings").update({"status": "sold"}).eq("id", body.listing_id).execute()
        else:
            supabase.from_("listings").update({"quantity_kg": new_quantity}).eq("id", body.listing_id).execute()

        return MarketplaceOrderResponse(**order_response.data[0])
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating order: {e}")
        raise HTTPException(status_code=500, detail="Failed to create order")


@app.get("/marketplace/orders", response_model=list[MarketplaceOrderResponse])
async def list_my_orders(
    current_user: str = Depends(get_current_user)
):
    """Get all orders for the current user (as buyer or seller)."""
    from supabase_client import supabase

    try:
        response = (
            supabase.from_("orders")
            .select("*")
            .or_(f"buyer_id.eq.{current_user},seller_id.eq.{current_user}")
            .order("created_at", desc=True)
            .execute()
        )

        if response.data:
            return [MarketplaceOrderResponse(**item) for item in response.data]
        return []
    except Exception as e:
        print(f"Error listing orders: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch orders")


# ============ Enterprise Dashboard Endpoints =============
# Organization, ESG, contamination, and API key management


class OrganizationCreate(BaseModel):
    """Request model for creating an organization."""
    name: str = Field(..., min_length=1, max_length=100, description="Organization name")
    logo_url: str | None = Field(None, description="URL to organization logo")


class OrganizationResponse(BaseModel):
    """Response model for organization data."""
    id: str
    name: str
    logo_url: str | None
    created_at: str
    member_count: int = 0


class MemberInvite(BaseModel):
    """Request model for inviting members."""
    email: str = Field(..., description="Email of the invitee")
    role: str = Field("member", description="Role: admin, member, or viewer")


class MemberResponse(BaseModel):
    """Response model for member data."""
    id: str
    user_id: str | None
    email: str | None
    role: str
    status: str
    invited_at: str
    accepted_at: str | None


class APIKeyCreate(BaseModel):
    """Request model for creating API keys."""
    name: str = Field(..., description="API key name")
    permissions: list[str] = Field(default_factory=list, description="List of permissions")
    expires_in_days: int = Field(90, ge=1, le=365, description="Expiry in days")


class APIKeyResponse(BaseModel):
    """Response model for API key data."""
    id: str
    name: str
    permissions: list[str]
    created_at: str
    expires_at: str | None
    key: str | None = None  # Only returned on creation


class ContaminationAnalytics(BaseModel):
    """Response model for contamination analytics."""
    total_tons_diverted: float
    contamination_rate: float
    co2_saved_kg: float
    by_material: dict


class ESGResponse(BaseModel):
    """Response model for ESG compliance report."""
    org_id: str
    reporting_period: str
    metrics: dict
    generated_at: str


# In-memory storage for demo/testing (production uses Supabase)
_enterprise_orgs: dict[str, dict] = {}
_enterprise_members: dict[str, list] = {}
_enterprise_api_keys: dict[str, dict] = {}


@app.post("/enterprise/orgs", response_model=OrganizationResponse)
async def create_organization(
    body: OrganizationCreate,
    current_user: str = Depends(get_current_user)
):
    """Create a new enterprise organization with the creator as admin."""
    import uuid
    from datetime import datetime

    org_id = str(uuid.uuid4())
    org = {
        "id": org_id,
        "name": body.name,
        "logo_url": body.logo_url,
        "created_by": current_user,
        "created_at": datetime.utcnow().isoformat(),
    }

    _enterprise_orgs[org_id] = org

    # Add creator as admin member
    member_id = str(uuid.uuid4())
    member = {
        "id": member_id,
        "org_id": org_id,
        "user_id": current_user,
        "role": "admin",
        "status": "accepted",
        "invited_at": datetime.utcnow().isoformat(),
        "accepted_at": datetime.utcnow().isoformat(),
    }
    if org_id not in _enterprise_members:
        _enterprise_members[org_id] = []
    _enterprise_members[org_id].append(member)

    return OrganizationResponse(
        id=org_id,
        name=org["name"],
        logo_url=org["logo_url"],
        created_at=org["created_at"],
        member_count=1,
    )


@app.get("/enterprise/orgs/{org_id}", response_model=OrganizationResponse)
async def get_organization(org_id: str, current_user: str = Depends(get_current_user)):
    """Get organization details."""
    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    org = _enterprise_orgs[org_id]
    members = _enterprise_members.get(org_id, [])

    return OrganizationResponse(
        id=org["id"],
        name=org["name"],
        logo_url=org["logo_url"],
        created_at=org["created_at"],
        member_count=len(members),
    )


@app.post("/enterprise/orgs/{org_id}/members", response_model=MemberResponse)
async def invite_member(
    org_id: str,
    body: MemberInvite,
    current_user: str = Depends(get_current_user)
):
    """Invite a team member to the organization."""
    import uuid
    from datetime import datetime

    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check if user is admin
    members = _enterprise_members.get(org_id, [])
    user_member = next((m for m in members if m.get("user_id") == current_user), None)
    if not user_member or user_member.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required to invite members")

    member_id = str(uuid.uuid4())
    member = {
        "id": member_id,
        "org_id": org_id,
        "user_id": None,
        "email": body.email,
        "role": body.role,
        "status": "pending",
        "invited_at": datetime.utcnow().isoformat(),
        "accepted_at": None,
    }
    members.append(member)
    _enterprise_members[org_id] = members

    return MemberResponse(**member)


@app.get("/enterprise/orgs/{org_id}/esg", response_model=ESGResponse)
async def get_esg_report(
    org_id: str,
    start_date: str | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: str | None = Query(None, description="End date (YYYY-MM-DD)"),
    current_user: str = Depends(get_current_user)
):
    """Get ESG compliance report for an organization."""
    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check membership
    members = _enterprise_members.get(org_id, [])
    user_member = next((m for m in members if m.get("user_id") == current_user), None)
    if not user_member or user_member.get("status") != "accepted":
        raise HTTPException(status_code=403, detail="Must be organization member")

    from datetime import datetime, timedelta

    end = datetime.utcnow()
    start = start_date and datetime.fromisoformat(start_date) if start_date else end - timedelta(days=90)

    # Calculate ESG metrics based on sorting activity
    # These are simulated values - in production, they'd come from analytics tables
    tons_diverted = round(len(members) * 15.5 + 120.3, 2)  # Base on member count and assumed activity
    co2_saved = round(tons_diverted * 850, 2)  # ~850kg CO2 per ton diverted
    recycling_rate = round(78.5 + len(members) * 0.5, 1)  # %
    contamination_rate = round(12.3 - len(members) * 0.2, 1)  # %

    metrics = {
        "tons_diverted": tons_diverted,
        "co2_saved_kg": co2_saved,
        "recycling_rate": recycling_rate,
        "contamination_rate": contamination_rate,
        "sorting_events": len(members) * 45,
        "active_users": len(members),
        "waste_reduction_tons": round(tons_diverted * 0.85, 2),
        "energy_saved_kwh": round(tons_diverted * 1200, 2),
        "water_saved_liters": round(tons_diverted * 3500, 2),
    }

    return ESGResponse(
        org_id=org_id,
        reporting_period=f"{start.isoformat()[:10]} to {end.isoformat()[:10]}",
        metrics=metrics,
        generated_at=datetime.utcnow().isoformat(),
    )


@app.get("/enterprise/orgs/{org_id}/contamination", response_model=ContaminationAnalytics)
async def get_contamination_analytics(
    org_id: str,
    current_user: str = Depends(get_current_user)
):
    """Get contamination analytics for an organization."""
    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check membership
    members = _enterprise_members.get(org_id, [])
    user_member = next((m for m in members if m.get("user_id") == current_user), None)
    if not user_member or user_member.get("status") != "accepted":
        raise HTTPException(status_code=403, detail="Must be organization member")

    # Simulate contamination analytics
    total_tons = round(len(members) * 22.5 + 250.0, 2)
    contamination_rate = round(8.5 + len(members) * 0.3, 1)

    return ContaminationAnalytics(
        total_tons_diverted=total_tons,
        contamination_rate=contamination_rate,
        co2_saved_kg=round(total_tons * 850, 2),
        by_material={
            "plastic": {"diverted_tons": total_tons * 0.45, "contamination_rate": 6.2},
            "metal": {"diverted_tons": total_tons * 0.20, "contamination_rate": 4.1},
            "organic": {"diverted_tons": total_tons * 0.25, "contamination_rate": 2.8},
            "glass": {"diverted_tons": total_tons * 0.10, "contamination_rate": 1.5},
        },
    )


@app.post("/enterprise/orgs/{org_id}/api-keys", response_model=APIKeyResponse)
async def generate_api_key(
    org_id: str,
    body: APIKeyCreate,
    current_user: str = Depends(get_current_user)
):
    """Generate a new API key for M2M integration."""
    import secrets
    import hashlib
    from datetime import datetime, timedelta

    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check if user is admin
    members = _enterprise_members.get(org_id, [])
    user_member = next((m for m in members if m.get("user_id") == current_user), None)
    if not user_member or user_member.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required to generate API keys")

    # Generate secure API key
    raw_key = secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

    key_id = str(uuid.uuid4())
    expires_at = datetime.utcnow() + timedelta(days=body.expires_in_days)

    api_key_data = {
        "id": key_id,
        "org_id": org_id,
        "name": body.name,
        "key_hash": key_hash,
        "permissions": body.permissions or ["read:analytics", "read:esg"],
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": expires_at.isoformat(),
        "last_used_at": None,
    }

    _enterprise_api_keys[key_id] = api_key_data

    return APIKeyResponse(
        id=key_id,
        name=body.name,
        permissions=body.permissions or ["read:analytics", "read:esg"],
        created_at=api_key_data["created_at"],
        expires_at=api_key_data["expires_at"],
        key=raw_key,  # Only returned once on creation
    )


# Enterprise routes
@app.get("/enterprise/orgs")
async def list_orgs(current_user: str = Depends(get_current_user)):
    """List organizations the user belongs to."""
    result = []
    for org_id, members in _enterprise_members.items():
        user_member = next((m for m in members if m.get("user_id") == current_user), None)
        if user_member and user_member.get("status") == "accepted":
            org = _enterprise_orgs.get(org_id, {})
            result.append(OrganizationResponse(
                id=org_id,
                name=org.get("name", "Unknown"),
                logo_url=org.get("logo_url"),
                created_at=org.get("created_at", ""),
                member_count=len(members),
            ))
    return {"organizations": result, "total": len(result)}


@app.get("/enterprise/orgs/{org_id}/members")
async def list_members(org_id: str, current_user: str = Depends(get_current_user)):
    """List all members of an organization."""
    if org_id not in _enterprise_orgs:
        raise HTTPException(status_code=404, detail="Organization not found")

    members = _enterprise_members.get(org_id, [])
    user_member = next((m for m in members if m.get("user_id") == current_user), None)
    if not user_member or user_member.get("status") != "accepted":
        raise HTTPException(status_code=403, detail="Must be organization member")

    return {
        "org_id": org_id,
        "members": members,
        "total": len(members),
    }


# Serve frontend static files in production (AFTER all API routes)
import os
from datetime import timedelta
from fastapi.responses import HTMLResponse

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    # Mount assets directory with Cache-Control headers
    class CachedStaticFiles(StaticFiles):
        """StaticFiles with Cache-Control headers for frontend assets."""
        async def get_response(self, path: str, request):
            response = await super().get_response(path, request)
            # Cache static assets for 1 year, HTML for 1 hour
            if path.endswith(('.js', '.css', '.png', '.jpg', '.webp', '.ico', '.svg')):
                response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
            elif path.endswith('.html'):
                response.headers['Cache-Control'] = 'public, max-age=3600'
            return response

    # Mount assets directory
    app.mount(
        "/assets",
        CachedStaticFiles(directory=os.path.join(static_dir, "assets")),
        name="assets",
    )

    # Serve PWA manifest.json
    @app.get("/manifest.json")
    async def serve_manifest():
        return FileResponse(os.path.join(static_dir, "manifest.json"),
                           media_type="application/json",
                           headers={'Cache-Control': 'public, max-age=86400'})

    # Serve service worker
    @app.get("/sw.js")
    async def serve_sw():
        return FileResponse(os.path.join(static_dir, "sw.js"),
                           media_type="application/javascript",
                           headers={'Cache-Control': 'no-cache'})

    # Serve icons
    if os.path.exists(os.path.join(static_dir, "icons")):
        app.mount(
            "/icons",
            StaticFiles(directory=os.path.join(static_dir, "icons")),
            name="icons",
        )

    # Serve index.html at root for SPA
    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(static_dir, "index.html"),
                           headers={'Cache-Control': 'public, max-age=3600'})

    # Catch-all for SPA routes (client-side routing) - MUST BE LAST
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Don't intercept API routes or static assets
        if (
            full_path.startswith("api/")
            or full_path.startswith("assets/")
            or full_path.startswith("rag/")
            or full_path.startswith("icons/")
            or full_path.startswith("enterprise/")
            or full_path == "sw.js"
            or full_path == "manifest.json"
        ):
            raise HTTPException(status_code=404, detail="Not found")
        return FileResponse(os.path.join(static_dir, "index.html"),
                           headers={'Cache-Control': 'public, max-age=3600'})


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
