# Add RAG for Municipal Rules Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Retrieval-Augmented Generation (RAG) for municipal recycling rules, enabling natural language queries to be answered with accurate, cited information from municipal documents stored in Supabase with pgvector.

**Architecture:** Extend existing Supabase setup with pgvector for semantic search. Add document ingestion pipeline for municipal PDFs/web pages. Implement RAG query endpoint that retrieves relevant rule chunks, feeds them to an LLM (or rule-based synthesis), and returns cited answers.

**Tech Stack:** Supabase (pgvector), Python (FastAPI), sentence-transformers (embeddings), LangChain or custom RAG pipeline, existing scraper for document ingestion

**Spec:** This plan implements the fifth priority task: "add RAG for municipal rules"

## Global Constraints

- Use existing Supabase database (pgvector extension required)
- Embeddings model: sentence-transformers/all-MiniLM-L6-v2 (fast, 384-dim, good quality)
- Chunk size: 500 tokens, overlap: 50 tokens
- Top-k retrieval: 5 chunks
- Response latency: <3s end-to-end
- Must cite sources (document title, URL, section)
- Support 3 cities initially: San Francisco, New York, Seattle
- Fallback to existing keyword-based search if RAG fails

## Review Focus

| Input Condition | Expected Behavior |
|-----------------|-------------------|
| Vague question ("plastic") | Retrieve relevant chunks, synthesize general answer with citations |
| Specific question ("PET #1 bottles in SF") | Retrieve precise chunks, direct answer with rule citation |
| Out-of-domain question ("electronics recycling") | Graceful fallback, suggest supported topics |
| No relevant chunks found | Fall back to keyword search or city defaults |
| Conflicting information in sources | Note discrepancy, cite both sources |
| Very long municipal PDFs | Chunked appropriately, metadata preserved |

---

### Task 1: Enable pgvector and Create Vector Schema

**Files:**
- Create: `supabase/migrations/20261215_enable_pgvector.sql`
- Modify: `backend/supabase_client.py` (add vector search function)

**Interfaces:**
- Consumes: Supabase project with pgvector extension
- Produces: `municipal_rules_chunks` table with embeddings, `search_municipal_rules` RPC

- [ ] **Step 1: Check pgvector availability**

```sql
-- Run in Supabase SQL editor
CREATE EXTENSION IF NOT EXISTS vector;
SELECT * FROM pg_extension WHERE extname = 'vector';
```

- [ ] **Step 2: Create migration for chunks table**

```sql
-- supabase/migrations/20261215_enable_pgvector.sql
CREATE TABLE IF NOT EXISTS municipal_rules_chunks (
  id BIGSERIAL PRIMARY KEY,
  city TEXT NOT NULL,
  material_type TEXT, -- plastics, metals, organics, etc.
  polymer_code TEXT, -- 1, 2, 5, 7 for plastics
  chunk_text TEXT NOT NULL,
  chunk_index INT NOT NULL,
  source_url TEXT,
  source_title TEXT,
  scraped_at TIMESTAMPTZ DEFAULT NOW(),
  embedding VECTOR(384), -- all-MiniLM-L6-v2 dimension
  metadata JSONB DEFAULT '{}'
);

-- Index for filtering
CREATE INDEX IF NOT EXISTS idx_chunks_city_material 
  ON municipal_rules_chunks (city, material_type);

-- Vector similarity index (HNSW for fast ANN)
CREATE INDEX IF NOT EXISTS idx_chunks_embedding 
  ON municipal_rules_chunks USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
```

- [ ] **Step 3: Create search RPC function**

```sql
-- Add to same migration or separate
CREATE OR REPLACE FUNCTION search_municipal_rules(
  query_embedding VECTOR(384),
  city_filter TEXT DEFAULT NULL,
  material_filter TEXT DEFAULT NULL,
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  id BIGINT,
  city TEXT,
  material_type TEXT,
  polymer_code TEXT,
  chunk_text TEXT,
  source_url TEXT,
  source_title TEXT,
  similarity FLOAT
)
LANGUAGE sql STABLE
AS $$
  SELECT
    mrc.id,
    mrc.city,
    mrc.material_type,
    mrc.polymer_code,
    mrc.chunk_text,
    mrc.source_url,
    mrc.source_title,
    1 - (mrc.embedding <=> query_embedding) AS similarity
  FROM municipal_rules_chunks mrc
  WHERE (city_filter IS NULL OR mrc.city = city_filter)
    AND (material_filter IS NULL OR mrc.material_type = material_filter)
    AND mrc.embedding IS NOT NULL
  ORDER BY mrc.embedding <=> query_embedding
  LIMIT match_count;
$$;
```

- [ ] **Step 4: Apply migration**

```bash
# Using Supabase CLI
supabase db push
# Or run SQL in Supabase dashboard
```

- [ ] **Step 5: Test vector search**

```sql
-- Test with dummy embedding
SELECT * FROM search_municipal_rules(
  '[0.1,0.2,...]'::vector(384), -- 384-dim vector
  'san_francisco',
  'plastics',
  3
);
```

- [ ] **Step 6: Commit schema**

```bash
git add supabase/migrations/20261215_enable_pgvector.sql
git commit -m "rag: add pgvector schema for municipal rules chunks"
```

---

### Task 2: Build Document Ingestion Pipeline

**Files:**
- Create: `backend/rag/ingest.py`
- Modify: `backend/scraper/` (integrate with existing scrapers)

**Interfaces:**
- Consumes: Scraped municipal documents (HTML, PDF), existing scraper output
- Produces: Chunked documents with embeddings inserted into `municipal_rules_chunks`

- [ ] **Step 1: Write failing test for ingestion**

```python
# backend/tests/test_rag_ingest.py
def test_chunk_document():
    from rag.ingest import chunk_text
    text = "Section 1: Plastic rules. PET #1 accepted. Section 2: Metal rules. Aluminum accepted."
    chunks = chunk_text(text, chunk_size=100, overlap=20)
    assert len(chunks) >= 2
    assert "PET #1" in chunks[0]
```

Run: `pytest backend/tests/test_rag_ingest.py::test_chunk_document -v`
Expected: FAIL (module doesn't exist)

- [ ] **Step 2: Implement text chunking**

```python
# backend/rag/ingest.py
import re
from typing import List, Dict

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks by tokens (approx words)."""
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

def chunk_by_sections(text: str) -> List[Dict]:
    """Smart chunking: split by headings/sections, preserve context."""
    # Split by common heading patterns
    sections = re.split(r'\n(?=\d+\.|\d+\.\d+|[A-Z][A-Z\s]+:)', text)
    chunks = []
    for section in sections:
        if len(section.strip()) < 50:
            continue
        sub_chunks = chunk_text(section.strip())
        for i, chunk in enumerate(sub_chunks):
            chunks.append({
                "text": chunk,
                "section_header": sections[0][:100] if sections else "",
                "chunk_index": i
            })
    return chunks
```

- [ ] **Step 3: Implement embedding generation**

```python
# backend/rag/ingest.py (continued)
from sentence_transformers import SentenceTransformer

_embedder = None

def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _embedder

def embed_texts(texts: List[str]) -> List[List[float]]:
    model = get_embedder()
    embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings.tolist()
```

- [ ] **Step 4: Implement document ingestion**

```python
# backend/rag/ingest.py (continued)
from supabase_client import supabase

async def ingest_document(
    city: str,
    material_type: str,
    text: str,
    source_url: str = "",
    source_title: str = "",
    polymer_code: str = None,
    metadata: dict = None
) -> int:
    """Chunk document, generate embeddings, store in Supabase."""
    chunks = chunk_by_sections(text)
    if not chunks:
        return 0
    
    chunk_texts = [c["text"] for c in chunks]
    embeddings = embed_texts(chunk_texts)
    
    records = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        records.append({
            "city": city,
            "material_type": material_type,
            "polymer_code": polymer_code,
            "chunk_text": chunk["text"],
            "chunk_index": chunk["chunk_index"],
            "source_url": source_url,
            "source_title": source_title,
            "embedding": embedding,
            "metadata": metadata or {}
        })
    
    # Batch insert
    response = supabase.from_("municipal_rules_chunks").insert(records).execute()
    return len(response.data) if response.data else 0
```

- [ ] **Step 5: Integrate with scrapers**

```python
# backend/rag/ingest.py (continued)
async def ingest_scraped_rules(city: str, scraped_data: dict, source_url: str):
    """Ingest rules from scraper output."""
    count = 0
    for material_type, rules in scraped_data.items():
        if isinstance(rules, dict):
            text = f"{material_type.title()} rules for {city}: "
            if material_type == "plastics":
                for code, accepted in rules.items():
                    text += f"Polymer #{code}: {'Accepted' if accepted else 'Not accepted'}. "
                    count += await ingest_document(
                        city, "plastics", text, source_url, 
                        f"{city} {material_type} rules", code
                    )
            elif material_type == "metals":
                for metal, accepted in rules.items():
                    text += f"{metal}: {'Accepted' if accepted else 'Not accepted'}. "
                    count += await ingest_document(
                        city, "metals", text, source_url,
                        f"{city} {material_type} rules"
                    )
            elif material_type == "organics":
                text += f"Accepted: {rules.get('accepted', False)}. "
                text += f"Compost bins: {rules.get('compost_bins', False)}. "
                text += f"Methane potential: {rules.get('methane_potential', 'N/A')}. "
                count += await ingest_document(
                    city, "organics", text, source_url,
                    f"{city} {material_type} rules"
                )
    return count
```

- [ ] **Step 6: Add ingestion CLI command**

```python
# backend/rag/ingest.py - add at bottom
if __name__ == "__main__":
    import asyncio
    import sys
    
    async def main():
        # Re-ingest all cities from scrapers
        from scraper.san_francisco import scrape_san_francisco_rules
        from scraper.new_york import scrape_new_york_rules
        from scraper.seattle import scrape_seattle_rules
        
        cities = {
            "san_francisco": (scrape_san_francisco_rules, "https://sfenvironment.org/"),
            "new_york": (scrape_new_york_rules, "https://www.nyc.gov/"),
            "seattle": (scrape_seattle_rules, "https://www.seattle.gov/"),
        }
        
        for city, (scraper, url) in cities.items():
            print(f"Ingesting {city}...")
            data = await scraper()
            count = await ingest_scraped_rules(city, data, url)
            print(f"  Inserted {count} chunks")
    
    asyncio.run(main())
```

- [ ] **Step 7: Run ingestion**

```bash
cd backend && python -m rag.ingest
# Should insert chunks for all 3 cities
```

- [ ] **Step 8: Commit ingestion pipeline**

```bash
git add backend/rag/ingest.py backend/tests/test_rag_ingest.py
git commit -m "rag: add document ingestion pipeline with chunking and embeddings"
```

---

### Task 3: Implement RAG Query Endpoint

**Files:**
- Create: `backend/rag/query.py`
- Modify: `backend/main.py` (add `/rag/ask` endpoint)

**Interfaces:**
- Consumes: User question, city, optional material filter
- Produces: Synthesized answer with citations

- [ ] **Step 1: Write failing test for RAG query**

```python
# backend/tests/test_rag_query.py
def test_rag_query_returns_cited_answer():
    from rag.query import rag_query
    import asyncio
    
    result = asyncio.run(rag_query("Can I recycle PET bottles in San Francisco?", "san_francisco"))
    assert "answer" in result
    assert "citations" in result
    assert len(result["citations"]) > 0
    assert "source_url" in result["citations"][0]
```

Run: `pytest backend/tests/test_rag_query.py::test_rag_query_returns_cited_answer -v`
Expected: FAIL (module doesn't exist)

- [ ] **Step 2: Implement RAG query logic**

```python
# backend/rag/query.py
from supabase_client import supabase
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any
import asyncio

_embedder = None

def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _embedder

async def retrieve_chunks(
    question: str, 
    city: str, 
    material_type: str = None, 
    top_k: int = 5
) -> List[Dict]:
    """Retrieve relevant chunks using semantic search."""
    model = get_embedder()
    query_embedding = model.encode([question], normalize_embeddings=True)[0].tolist()
    
    # Call Supabase RPC
    params = {"query_embedding": query_embedding, "match_count": top_k}
    if city:
        params["city_filter"] = city
    if material_type:
        params["material_filter"] = material_type
    
    response = supabase.rpc("search_municipal_rules", params).execute()
    return response.data or []

def extract_material_type(question: str) -> str:
    """Extract material type from question for filtering."""
    q = question.lower()
    if any(w in q for w in ["plastic", "bottle", "container", "pet", "hdpe", "polymer"]):
        return "plastics"
    if any(w in q for w in ["metal", "can", "aluminum", "steel", "tin", "foil"]):
        return "metals"
    if any(w in q for w in ["organic", "food", "compost", "yard", "garden"]):
        return "organics"
    if any(w in q for w in ["glass", "bottle", "jar"]):
        return "glass"
    if any(w in q for w in ["paper", "cardboard", "box"]):
        return "paper"
    return None

def synthesize_answer(question: str, chunks: List[Dict], city: str) -> Dict:
    """Synthesize answer from retrieved chunks (rule-based for now, LLM later)."""
    if not chunks:
        return {
            "answer": f"I couldn't find specific rules for '{question}' in {city.replace('_', ' ').title()}. Please check the municipal website or try a more specific question.",
            "confidence": 0.3,
            "citations": []
        }
    
    # Simple rule-based synthesis based on chunk content
    city_name = city.replace('_', ' ').title()
    answer_parts = []
    citations = []
    
    for chunk in chunks[:3]:  # Use top 3
        text = chunk["chunk_text"]
        source = chunk.get("source_title", "Municipal rules")
        url = chunk.get("source_url", "")
        
        # Extract key info
        if "accepted" in text.lower() or "not accepted" in text.lower():
            answer_parts.append(text)
            citations.append({
                "source_title": source,
                "source_url": url,
                "excerpt": text[:200],
                "similarity": chunk.get("similarity", 0)
            })
    
    if not answer_parts:
        answer_parts = [chunks[0]["chunk_text"]]
        citations.append({
            "source_title": chunks[0].get("source_title", "Municipal rules"),
            "source_url": chunks[0].get("source_url", ""),
            "excerpt": chunks[0]["chunk_text"][:200],
            "similarity": chunks[0].get("similarity", 0)
        })
    
    answer = f"Based on {city_name} municipal rules: " + " ".join(answer_parts)
    
    return {
        "answer": answer,
        "confidence": min(0.9, max(c.get("similarity", 0.5) for c in citations)),
        "citations": citations
    }

async def rag_query(question: str, city: str = "san_francisco") -> Dict:
    """Main RAG query function."""
    material_type = extract_material_type(question)
    chunks = await retrieve_chunks(question, city, material_type, top_k=5)
    result = synthesize_answer(question, chunks, city)
    result["retrieved_chunks"] = len(chunks)
    result["material_type_filter"] = material_type
    return result
```

- [ ] **Step 3: Add RAG endpoint to main.py**

```python
# In backend/main.py, add new endpoint:
from rag.query import rag_query

class RAGAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    city: str = Field("san_francisco")

@app.post("/rag/ask")
async def rag_ask_endpoint(request: RAGAskRequest):
    """RAG-powered natural language query with citations."""
    try:
        result = await rag_query(request.question.strip(), request.city)
        return {
            "question": request.question,
            "city": request.city,
            "answer": result["answer"],
            "confidence": result["confidence"],
            "citations": result["citations"],
            "retrieved_chunks": result["retrieved_chunks"],
            "material_type_filter": result["material_type_filter"]
        }
    except Exception as e:
        print(f"RAG query error: {e}")
        raise HTTPException(status_code=500, detail="RAG query failed")
```

- [ ] **Step 4: Test RAG endpoint**

```bash
# Start backend
cd backend && python main.py

# Test
curl -X POST http://localhost:8000/rag/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Can I recycle PET #1 bottles in San Francisco?", "city": "san_francisco"}'
```

- [ ] **Step 5: Commit RAG query**

```bash
git add backend/rag/query.py backend/main.py backend/tests/test_rag_query.py
git commit -m "rag: add RAG query endpoint with semantic search and cited answers"
```

---

### Task 4: Add LLM-Based Answer Synthesis (Optional Enhancement)

**Files:**
- Modify: `backend/rag/query.py`
- Add: LLM integration (OpenAI, Anthropic, or local)

**Interfaces:**
- Consumes: Retrieved chunks + question
- Produces: Natural language answer with citations

- [ ] **Step 1: Evaluate if needed**

If rule-based synthesis is sufficient for hackathon demo, skip this task.
Document decision.

- [ ] **Step 2: Add LLM synthesis option**

```python
# backend/rag/query.py - add LLM synthesis
async def synthesize_with_llm(question: str, chunks: List[Dict], city: str) -> Dict:
    """Use LLM to synthesize answer from chunks."""
    # Prepare context
    context = "\n\n".join([
        f"Source: {c.get('source_title', 'Rules')}\n{c['chunk_text']}"
        for c in chunks[:5]
    ])
    
    prompt = f"""Answer the question based ONLY on the provided context from {city.replace('_', ' ').title()} municipal rules.
If the context doesn't contain the answer, say so.
Cite sources using [Source: title] format.

Context:
{context}

Question: {question}

Answer:"""
    
    # Call LLM (example with Anthropic)
    # import anthropic
    # client = anthropic.Anthropic()
    # response = client.messages.create(...)
    
    # For now, fallback to rule-based
    return synthesize_answer(question, chunks, city)
```

- [ ] **Step 3: Add environment variable for LLM API key**

```python
# In main.py or config
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none")  # none, anthropic, openai
```

- [ ] **Step 4: Commit LLM integration (if implemented)**

```bash
git add backend/rag/query.py
git commit -m "rag: add optional LLM-based answer synthesis"
```

---

### Task 5: Integrate RAG with Frontend

**Files:**
- Modify: `frontend/src/api/client.js` (add RAG method)
- Modify: `frontend/src/App.jsx` (add RAG chat mode)

**Interfaces:**
- Consumes: `/rag/ask` endpoint
- Produces: UI toggle between standard chat and RAG chat

- [ ] **Step 1: Add RAG method to API client**

```javascript
// frontend/src/api/client.js
async ragAsk(question, city = 'san_francisco') {
  return this.request('/rag/ask', {
    method: 'POST',
    body: JSON.stringify({ question, city })
  })
}
```

- [ ] **Step 2: Add RAG mode toggle in App.jsx**

```jsx
const [useRAG, setUseRAG] = useState(false)

// In chat form:
<label className="flex items-center gap-2 text-sm text-gray-600">
  <input 
    type="checkbox" 
    checked={useRAG} 
    onChange={(e) => setUseRAG(e.target.checked)} 
    className="rounded border-gray-300"
  />
  Use RAG (cited answers)
</label>

// In handleAsk:
const data = useRAG 
  ? await apiClient.ragAsk(question, city)
  : await apiClient.ask(question, city)

// Display citations if RAG:
{useRAG && chatResult?.citations && (
  <details className="mt-2">
    <summary className="text-xs text-gray-500 cursor-pointer">View sources</summary>
    <ul className="text-xs text-gray-600 mt-1 space-y-1">
      {chatResult.citations.map((c, i) => (
        <li key={i}>
          <a href={c.source_url} target="_blank" rel="noopener" className="underline hover:text-primary-500">
            {c.source_title}
          </a>
          <span className="text-gray-400"> - similarity: {(c.similarity * 100).toFixed(0)}%</span>
        </li>
      ))}
    </ul>
  </details>
)}
```

- [ ] **Step 3: Test frontend integration**

```bash
cd frontend && npm run dev
# Test RAG chat mode
```

- [ ] **Step 4: Commit frontend integration**

```bash
git add frontend/src/api/client.js frontend/src/App.jsx
git commit -m "feat: add RAG chat mode to frontend with citation display"
```

---

### Task 6: Add Ingestion Scheduler and Monitoring

**Files:**
- Modify: `backend/scraper/scheduler.py` (add RAG ingestion after scraping)
- Create: `backend/rag/monitor.py` (health checks)

**Interfaces:**
- Consumes: Scraper scheduler, RAG ingestion
- Produces: Automatic re-ingestion when rules update, monitoring endpoints

- [ ] **Step 1: Hook ingestion into scheduler**

```python
# backend/scraper/scheduler.py - in scrape_and_update method
async def scrape_and_update(self, city: str):
    # ... existing scraping ...
    scraped_data = await scraper_func()
    
    # Ingest into RAG
    from rag.ingest import ingest_scraped_rules
    source_url = self.city_sources.get(city, "")
    await ingest_scraped_rules(city, scraped_data, source_url)
    
    # ... existing cache update ...
```

- [ ] **Step 2: Add RAG health check**

```python
# backend/rag/monitor.py
from supabase_client import supabase

async def rag_health_check() -> Dict:
    """Check RAG system health."""
    try:
        # Check chunks table
        chunks_count = supabase.from_("municipal_rules_chunks") \
            .select("count", count="exact") \
            .execute()
        
        # Check embeddings coverage
        with_embeddings = supabase.from_("municipal_rules_chunks") \
            .select("count", count="exact") \
            .not_.is_("embedding", "null") \
            .execute()
        
        # Check cities covered
        cities = supabase.from_("municipal_rules_chunks") \
            .select("city") \
            .distinct() \
            .execute()
        
        return {
            "status": "healthy",
            "total_chunks": chunks_count.count or 0,
            "chunks_with_embeddings": with_embeddings.count or 0,
            "cities_covered": [c["city"] for c in (cities.data or [])],
            "embedding_coverage_pct": round((with_embeddings.count or 0) / max(chunks_count.count or 1, 1) * 100, 1)
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

- [ ] **Step 3: Add health endpoint**

```python
# backend/main.py
from rag.monitor import rag_health_check

@app.get("/rag/health")
async def rag_health():
    return await rag_health_check()
```

- [ ] **Step 4: Commit scheduler integration**

```bash
git add backend/scraper/scheduler.py backend/rag/monitor.py backend/main.py
git commit -m "rag: integrate ingestion with scheduler and add health monitoring"
```

---

### Task 7: Evaluation and Documentation

**Files:**
- Create: `docs/rag_evaluation.md`
- Create: `backend/tests/test_rag_evaluation.py`

**Interfaces:**
- Consumes: RAG system, test questions
- Produces: Evaluation metrics (retrieval accuracy, answer quality)

- [ ] **Step 1: Create evaluation test set**

```python
# backend/tests/test_rag_evaluation.py
RAG_TEST_CASES = [
    {
        "question": "Can I recycle PET #1 plastic bottles in San Francisco?",
        "city": "san_francisco",
        "expected_material": "plastics",
        "expected_answer_contains": ["accepted", "PET", "1"]
    },
    {
        "question": "Are aluminum cans accepted in New York recycling?",
        "city": "new_york",
        "expected_material": "metals",
        "expected_answer_contains": ["aluminum", "accepted"]
    },
    {
        "question": "Does Seattle have composting for food scraps?",
        "city": "seattle",
        "expected_material": "organics",
        "expected_answer_contains": ["compost", "accepted", "food"]
    },
    {
        "question": "Can I recycle glass jars in San Francisco?",
        "city": "san_francisco",
        "expected_material": "glass",
        "expected_answer_contains": ["glass", "accepted"]
    },
]
```

- [ ] **Step 2: Run evaluation**

```python
# backend/tests/test_rag_evaluation.py
async def evaluate_rag():
    from rag.query import rag_query
    
    results = []
    for case in RAG_TEST_CASES:
        result = await rag_query(case["question"], case["city"])
        
        # Check retrieval
        retrieved = result["retrieved_chunks"] > 0
        has_citations = len(result["citations"]) > 0
        answer_contains = all(
            word.lower() in result["answer"].lower() 
            for word in case["expected_answer_contains"]
        )
        
        results.append({
            "question": case["question"],
            "retrieved": retrieved,
            "has_citations": has_citations,
            "answer_contains_expected": answer_contains,
            "confidence": result["confidence"]
        })
    
    # Summary
    total = len(results)
    retrieved_pct = sum(1 for r in results if r["retrieved"]) / total * 100
    citations_pct = sum(1 for r in results if r["has_citations"]) / total * 100
    answer_pct = sum(1 for r in results if r["answer_contains_expected"]) / total * 100
    
    print(f"Retrieval rate: {retrieved_pct:.0f}%")
    print(f"Citation rate: {citations_pct:.0f}%")
    print(f"Answer relevance: {answer_pct:.0f}%")
    print(f"Avg confidence: {sum(r['confidence'] for r in results)/total:.2f}")
    
    return results
```

- [ ] **Step 3: Document results**

Create `docs/rag_evaluation.md` with metrics and example Q&A pairs.

- [ ] **Step 4: Commit evaluation**

```bash
git add backend/tests/test_rag_evaluation.py docs/rag_evaluation.md
git commit -m "rag: add evaluation test suite and document results"
```

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-15-add-rag-municipal-rules.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend Subagent-driven for Tasks 1-3 (database schema, ingestion pipeline, RAG query are core backend changes that benefit from independent review), then Native for Tasks 4-7 (frontend integration, evaluation are more straightforward). Does the plan capture what you want, and which approach should we use?**