-- Enable pgvector extension for semantic search
CREATE EXTENSION IF NOT EXISTS vector;

-- Municipal rules chunks table for RAG
CREATE TABLE IF NOT EXISTS municipal_rules_chunks (
    id BIGSERIAL PRIMARY KEY,
    city TEXT NOT NULL,
    material_type TEXT, -- plastics, metals, organics, glass, paper, etc.
    polymer_code TEXT, -- 1, 2, 5, 7 for plastics
    chunk_text TEXT NOT NULL,
    chunk_index INT NOT NULL,
    source_url TEXT,
    source_title TEXT,
    scraped_at TIMESTAMPTZ DEFAULT NOW(),
    embedding VECTOR(384), -- all-MiniLM-L6-v2 dimension
    metadata JSONB DEFAULT '{}'
);

-- Index for filtering by city and material
CREATE INDEX IF NOT EXISTS idx_chunks_city_material
    ON municipal_rules_chunks (city, material_type);

-- HNSW index for fast approximate nearest neighbor search
CREATE INDEX IF NOT EXISTS idx_chunks_embedding
    ON municipal_rules_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- RPC function for semantic search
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

-- Grant access to anon and authenticated roles
GRANT SELECT ON municipal_rules_chunks TO anon, authenticated;
GRANT EXECUTE ON FUNCTION search_municipal_rules TO anon, authenticated;

-- Enable RLS
ALTER TABLE municipal_rules_chunks ENABLE ROW LEVEL SECURITY;

-- Policy: allow read access to all (public municipal data)
CREATE POLICY "Allow public read access to municipal rules chunks"
    ON municipal_rules_chunks
    FOR SELECT
    TO anon, authenticated
    USING (true);