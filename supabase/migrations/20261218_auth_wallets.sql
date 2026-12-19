-- SortSage Auth & Wallet Migration
-- Run this in Supabase SQL Editor to create auth + wallet tables with RLS

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============ PROFILES TABLE ============
-- Extends Supabase auth.users with additional metadata
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID REFERENCES auth.users(id) ON DELETE CASCADE PRIMARY KEY,
    username TEXT UNIQUE,
    display_name TEXT,
    avatar_url TEXT,
    city TEXT DEFAULT 'san_francisco',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- RLS: Users can read all profiles, but only update their own
-- NOTE: "Profiles are viewable by everyone" policy removed for security.
-- Only authenticated users can view their own profile, and usernames are not publicly enumerable.
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Restrict profile visibility: users can only view their own profile
CREATE POLICY "Users can view own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

-- Users can still update their own profile
CREATE POLICY "Users can update own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

-- Users can insert their own profile (via on_auth_user_created trigger)
CREATE POLICY "Users can insert own profile"
    ON public.profiles FOR INSERT
    WITH CHECK (auth.uid() = id);

CREATE POLICY "Users can update own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

CREATE POLICY "Users can insert own profile"
    ON public.profiles FOR INSERT
    WITH CHECK (auth.uid() = id);

-- Auto-create profile on signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, display_name, username)
    VALUES (
        NEW.id,
        COALESCE(NEW.raw_user_meta_data->>'name', split_part(NEW.email, '@', 1)),
        split_part(NEW.email, '@', 1)
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- ============ WALLETS TABLE ============
CREATE TABLE IF NOT EXISTS public.wallets (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE UNIQUE,
    balance NUMERIC(10,2) DEFAULT 0,
    total_earned NUMERIC(10,2) DEFAULT 0,
    total_spent NUMERIC(10,2) DEFAULT 0,
    transactions JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- RLS: Users can only access their own wallet
ALTER TABLE public.wallets ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own wallet"
    ON public.wallets FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can update own wallet"
    ON public.wallets FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own wallet"
    ON public.wallets FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- ============ TRANSACTIONS TABLE ============
-- Detailed transaction history (wallets.transactions is a denormalized cache)
CREATE TABLE IF NOT EXISTS public.transactions (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    wallet_id BIGINT REFERENCES public.wallets(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('earn', 'spend', 'referral', 'bonus')),
    amount NUMERIC(10,2) NOT NULL,
    material TEXT,
    city TEXT,
    deal_key TEXT,
    reference_id TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for faster leaderboard queries
CREATE INDEX IF NOT EXISTS idx_transactions_user_created
    ON public.transactions (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_wallets_balance
    ON public.wallets (balance DESC);

-- RLS: Users can only access their own transactions
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own transactions"
    ON public.transactions FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own transactions"
    ON public.transactions FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- ============ REFERRAL CODES TABLE ============
CREATE TABLE IF NOT EXISTS public.referral_codes (
    code TEXT PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE UNIQUE,
    uses_count INT DEFAULT 0,
    max_uses INT DEFAULT 50,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- RLS
ALTER TABLE public.referral_codes ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own referral code"
    ON public.referral_codes FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own referral code"
    ON public.referral_codes FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own referral code"
    ON public.referral_codes FOR UPDATE
    USING (auth.uid() = user_id);

-- Public read for referral validation
CREATE POLICY "Anyone can validate referral code"
    ON public.referral_codes FOR SELECT
    USING (true);

-- ============ HELPER FUNCTIONS ============

-- Generate referral code
CREATE OR REPLACE FUNCTION public.generate_referral_code(p_user_id UUID)
RETURNS TEXT AS $$
DECLARE
    v_code TEXT;
    v_exists BOOLEAN;
BEGIN
    LOOP
        v_code := upper(substring(md5(random()::text || clock_timestamp()::text) from 1 for 8));
        SELECT EXISTS(SELECT 1 FROM public.referral_codes WHERE code = v_code) INTO v_exists;
        IF NOT v_exists THEN
            EXIT;
        END IF;
    END LOOP;

    INSERT INTO public.referral_codes (code, user_id)
    VALUES (v_code, p_user_id)
    ON CONFLICT (user_id) DO UPDATE SET code = EXCLUDED.code;

    RETURN v_code;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Get or create wallet
CREATE OR REPLACE FUNCTION public.get_or_create_wallet(p_user_id UUID)
RETURNS public.wallets AS $$
DECLARE
    v_wallet public.wallets;
BEGIN
    -- Try to get existing wallet
    SELECT * INTO v_wallet
    FROM public.wallets
    WHERE user_id = p_user_id;

    -- Create if not exists
    IF v_wallet IS NULL THEN
        INSERT INTO public.wallets (user_id, balance, transactions)
        VALUES (p_user_id, 0, '[]')
        RETURNING * INTO v_wallet;
    END IF;

    RETURN v_wallet;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============ GRANT PERMISSIONS ============
GRANT SELECT ON public.profiles TO anon, authenticated;
GRANT INSERT, UPDATE ON public.profiles TO authenticated;
GRANT SELECT ON public.wallets TO anon, authenticated;
GRANT INSERT, UPDATE ON public.wallets TO authenticated;
GRANT SELECT ON public.transactions TO anon, authenticated;
GRANT INSERT ON public.transactions TO authenticated;
GRANT SELECT ON public.referral_codes TO anon, authenticated;
GRANT INSERT, UPDATE ON public.referral_codes TO authenticated;
GRANT EXECUTE ON FUNCTION public.generate_referral_code(UUID) TO authenticated;
GRANT EXECUTE ON FUNCTION public.get_or_create_wallet(UUID) TO authenticated;