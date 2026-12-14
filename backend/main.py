"""SortSage Backend - Agentic Sorting Concierge"""
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from agents.material_selector import select_material_agents
import numpy as np
from datetime import datetime
from typing import List, Dict, Any

app = FastAPI(title="SortSage API", version="1.0.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory knowledge store (for demo)
knowledge_base = {
    "plastics": {
        "1": {"name": "PET", "accepted": True, "recycling_process": "Reprocessed into new bottles", "common_items": ["bottles", "containers"]},
        "2": {"name": "HDPE", "accepted": True, "recycling_process": "Reprocessed into milk jugs, bottles", "common_items": ["milk jugs", "detergent bottles", "yogurt containers"]},
        "5": {"name": "PP", "accepted": True, "recycling_process": "Reprocessed into bottle caps and straws", "common_items": ["bottle caps", "straws"]},
        "7": {"name": "Other", "accepted": False, "recycling_process": "Not commonly recycled curbside", "common_items": ["sippy cups", "straws"]},
    },
    "metals": {
        "aluminum": {"name": "Aluminum", "accepted": True, "recycling_process": "Melted and recycled", "common_items": ["cans", "foil"]},
        "steel": {"name": "Steel", "accepted": True, "recycling_process": "Shredded and melted", "common_items": ["food cans", "beverage cans"]},
    },
    "organics": {
        "food_waste": {"name": "Food Waste", "accepted": True, "composting_available": True, "methane_potential": "high"},
    }
}

# Sample municipal rules (for demo - would be scraped in production)
SAMPLE_MUNICIPAL_RULES = {
    "san_francisco": {
        "plastics": {"1": True, "2": True, "5": True, "7": False},
        "metals": {"aluminum": True, "steel": True},
        "organics": {"accepted": True, "compost_bins": True}
    },
    "new_york": {
        "plastics": {"1": True, "2": True, "5": False},
        "metals": {"aluminum": True, "steel": False},
        "organics": {"accepted": False}
    },
    "seattle": {
        "plastics": {"1": True, "2": True, "5": True, "7": False},
        "metals": {"aluminum": True, "steel": True},
        "organics": {"accepted": True, "compost_bins": True}
    }
}

@app.get("/")
async def root():
    return {
        "message": "SortSage API - Ask anything about recycling. Get expert answers.",
        "version": "1.0.0",
        "demo_mode": True
    }

@app.get("/cities")
async def get_cities():
    return {"cities": list(SAMPLE_MUNICIPAL_RULES.keys())}

def detect_material_type(filename: str) -> tuple:
    """Returns (material_type, subtype) based on filename heuristics (demo mode)"""
    name = filename.lower()
    
    PLASTIC_KEYWORDS = {
        "1": ["bottle", "pet", "water"],
        "2": ["jug", "hdpe", "hdmilk", "yogurt"],
        "5": ["cap", "pp", "straw"],
        "7": ["other", "sippy"]
    }
    
    if any(k in name for k in ["plastic", "container"]):
        for code, keywords in PLASTIC_KEYWORDS.items():
            if any(k in name for k in keywords):
                return "plastic", code
        return "plastic", "1"
    
    elif "can" in name or "aluminum" in name:
        return "metal", "aluminum"
    
    elif "food" in name or "compost" in name:
        return "organic", "food_waste"
    
    return "unknown", None

@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...), city: str = "san_francisco"):
    filename = file.filename or "item.jpg"
    material_type, material_subtype = detect_material_type(filename)
    city_rules = SAMPLE_MUNICIPAL_RULES.get(city, SAMPLE_MUNICIPAL_RULES["san_francisco"])
    
    responses = []
    
    if material_type == "plastic":
        plastic_data = knowledge_base["plastics"].get(material_subtype, {})
        city_accepts = city_rules["plastics"].get(material_subtype, False)
        response = {
            "material": "Plastic",
            "polymer_code": material_subtype,
            "polymer_name": plastic_data.get("name", "Unknown"),
            "accepted_in_area": city_accepts,
            "recycling_process": plastic_data.get("recycling_process", "Unknown"),
            "common_items": plastic_data.get("common_items", []),
            "tip": "Remove labels and caps if required locally",
            "confidence": 0.85,
            "sources": ["Municipal website", "Industry standards", "EPA guidelines"]
        }
        responses.append(response)
        
    elif material_type == "metal":
        metal_data = knowledge_base["metals"].get(material_subtype, {})
        city_accepts = city_rules["metals"].get(material_subtype, False)
        response = {
            "material": "Metal",
            "type": metal_data.get("name", "Unknown"),
            "accepted_in_area": city_accepts,
            "recycling_process": metal_data.get("recycling_process", "Unknown"),
            "common_items": metal_data.get("common_items", []),
            "tip": "Empty containers completely - no food residue",
            "confidence": 0.92,
            "sources": ["Municipal guidelines", "Metal industry data"]
        }
        responses.append(response)
        
    elif material_type == "organic":
        organic_data = knowledge_base["organics"].get(material_subtype, {})
        city_rules_data = city_rules.get("organics", {})
        response = {
            "material": "Organic Waste",
            "accepted": city_rules_data.get("accepted", False),
            "composting_available": city_rules_data.get("compost_bins", False),
            "methane_potential": organic_data.get("methane_potential", "N/A"),
            "tip": "Check if your city has curbside compost or drop-off locations",
            "confidence": 0.78,
            "sources": ["Organic waste management guidelines"]
        }
        responses.append(response)
        
    else:
        response = {
            "material": "Unknown",
            "tip": "Please try a clearer image or search manually by material type",
            "confidence": 0.30,
            "suggestion": "Upload image of plastic bottle, metal can, or organic waste"
        }
        responses.append(response)
    
    result = {
        "analysis_timestamp": datetime.now().isoformat(),
        "city": city,
        "agents_consulted": len(responses),
        "responses": responses,
        "summary": f"{material_type.capitalize()} item analysis complete. " + 
                  (f"Accepted in {city}" if any(r.get('accepted_in_area', False) for r in responses) else f"Not accepted in {city}"),
        "impact_estimate": "Correct sorting reduces contamination by ~15-25%" if material_type != "unknown" else "N/A"
    }
    
    return result

@app.post("/ask")
async def ask_question(question: Dict[str, str]):
    q = question.get("question", "")
    city = question.get("city", "san_francisco")
    material_agents = select_material_agents(q)
    
    results = []
    for agent_name in material_agents:
        result = {
            "agent": agent_name,
            "answer": f"Based on {agent_name.replace('_', ' ').title()} analysis for {city.replace('_', ' ').title()}, here's what you need to know...",
            "confidence": 0.85,
            "recommendation": "Proceed with sorting as instructed"
        }
        results.append(result)
    
    return {
        "question": q,
        "agents_consulted": material_agents,
        "results": results,
        "final_answer": " ".join([r["answer"] for r in results])
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
