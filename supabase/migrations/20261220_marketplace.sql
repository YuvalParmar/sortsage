-- SortSage Marketplace MVP Migration
-- Tables for waste material marketplace listings and orders

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============ LISTINGS TABLE ============
-- Users can list recyclable materials for sale to buyers
CREATE TABLE IF NOT EXISTS public.listings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seller_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    material_type TEXT NOT NULL, -- plastic_1, metal, organic, etc.
    quantity_kg NUMERIC NOT NULL CHECK (quantity_kg > 0),
    price_per_kg NUMERIC NOT NULL CHECK (price_per_kg >= 0),
    location_city TEXT,
    location_lat DECIMAL(9,6),
    location_lng DECIMAL(9,6),
    description TEXT,
    images TEXT[], -- Array of image URLs
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'sold', 'deleted')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for efficient searching
CREATE INDEX IF NOT EXISTS idx_listings_status ON public.listings (status);
CREATE INDEX IF NOT EXISTS idx_listings_material_type ON public.listings (material_type);
CREATE INDEX IF NOT EXISTS idx_listings_location_city ON public.listings (location_city);
CREATE INDEX IF NOT EXISTS idx_listings_seller_id ON public.listings (seller_id);
CREATE INDEX IF NOT EXISTS idx_listings_created_at DESC ON public.listings (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_listings_price_per_kg ON public.listings (price_per_kg);

-- RLS: Users can only manage their own listings; others can view active ones
ALTER TABLE public.listings ENABLE ROW LEVEL SECURITY;

-- Anyone can view active listings (public marketplace)
CREATE POLICY "Anyone can view active listings"
    ON public.listings FOR SELECT
    USING (status = 'active');

-- Users can insert new listings
CREATE POLICY "Users can create listings"
    ON public.listings FOR INSERT
    WITH CHECK (auth.uid() = seller_id);

-- Users can update their own listings
CREATE POLICY "Users can update own listings"
    ON public.listings FOR UPDATE
    USING (auth.uid() = seller_id);

-- Users can delete (set status to deleted) their own active listings
CREATE POLICY "Users can delete own listings"
    ON public.listings FOR DELETE
    USING (auth.uid() = seller_id AND status = 'active');

-- ============ ORDERS TABLE ============
-- Buyers can purchase quantities from listings
CREATE TABLE IF NOT EXISTS public.orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    listing_id UUID REFERENCES listings(id) ON DELETE CASCADE,
    buyer_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    seller_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    quantity_kg NUMERIC NOT NULL CHECK (quantity_kg > 0),
    total_price NUMERIC NOT NULL CHECK (total_price >= 0),
    platform_fee NUMERIC NOT NULL CHECK (platform_fee >= 0), -- 10%
    seller_earnings NUMERIC GENERATED ALWAYS AS (total_price - platform_fee) STORED,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'paid', 'shipped', 'delivered', 'completed', 'cancelled', 'disputed')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for efficient queries
CREATE INDEX IF NOT EXISTS idx_orders_buyer_id ON public.orders (buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_seller_id ON public.orders (seller_id);
CREATE INDEX IF NOT EXISTS idx_orders_listing_id ON public.orders (listing_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON public.orders (status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at DESC ON public.orders (created_at DESC);

-- RLS: Users can only access their own orders
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;

-- Users can view their own orders (as buyer or seller)
CREATE POLICY "Users can view own orders"
    ON public.orders FOR SELECT
    USING (auth.uid() = buyer_id OR auth.uid() = seller_id);

-- Users can create orders (anyone can buy)
CREATE POLICY "Anyone can create orders"
    ON public.orders FOR INSERT
    WITH CHECK (auth.uid() = buyer_id);

-- Users can update status of their own orders (seller: shipped, delivered; buyer: paid, completed)
CREATE POLICY "Users can update own orders"
    ON public.orders FOR UPDATE
    USING (auth.uid() = buyer_id OR auth.uid() = seller_id);

-- ============ MATERIAL_TYPE_ENUM ============
-- Reference table for valid material types with colors
CREATE TABLE IF NOT EXISTS public.material_types (
    code TEXT PRIMARY KEY, -- plastic_1, metal, organic, etc.
    category TEXT NOT NULL, -- plastic, metal, organic, paper, glass, e-waste
    name TEXT NOT NULL,
    color TEXT NOT NULL, -- pet, steel, soil, paper, glass, warning
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Pre-populate common material types
INSERT INTO public.material_types (code, category, name, color, description) VALUES
    ('plastic_1', 'plastic', 'PET', 'pet', 'Polyethylene terephthalate - bottles, containers'),
    ('plastic_2', 'plastic', 'HDPE', 'pet', 'High-density polyethylene - milk jugs, detergent'),
    ('plastic_5', 'plastic', 'PP', 'pet', 'Polypropylene - bottle caps, straws'),
    ('plastic_7', 'plastic', 'Other', 'pet', 'Other plastics'),
    ('metal_aluminum', 'metal', 'Aluminum', 'steel', 'Aluminum cans, foil'),
    ('metal_steel', 'metal', 'Steel', 'steel', 'Steel cans, scrap metal'),
    ('organic', 'organic', 'Organic Waste', 'soil', 'Food waste, yard trimmings'),
    ('paper', 'paper', 'Paper', 'paper', 'Cardboard, newspapers, office paper'),
    ('glass', 'glass', 'Glass', 'pet', 'Bottles, jars, window glass')
ON CONFLICT (code) DO NOTHING;

-- RLS: Anyone can read material types
ALTER TABLE public.material_types ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Anyone can read material types"
    ON public.material_types FOR SELECT
    USING (true);

-- ============ TRIGGER FOR UPDATED_AT ============
CREATE OR REPLACE FUNCTION public.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER if not exists update_listings_updated_at
    BEFORE UPDATE ON public.listings
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER if not exists update_orders_updated_at
    BEFORE UPDATE ON public.orders
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

-- ============ GRANT PERMISSIONS ============
GRANT SELECT ON public.listings TO anon, authenticated;
GRANT INSERT, UPDATE, DELETE ON public.listings TO authenticated;

GRANT SELECT ON public.orders TO anon, authenticated;
GRANT INSERT, UPDATE ON public.orders TO authenticated;

GRANT SELECT ON public.material_types TO anon, authenticated;