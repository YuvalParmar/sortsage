CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    logo_url TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID REFERENCES auth.users
);

CREATE TABLE org_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations,
    user_id UUID REFERENCES auth.users,
    role TEXT CHECK (role IN ('admin', 'member', 'viewer')),
    invited_email TEXT,
    status TEXT DEFAULT 'pending',
    invited_at TIMESTAMPTZ DEFAULT NOW(),
    accepted_at TIMESTAMPTZ
);

CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations,
    name TEXT NOT NULL,
    key_hash TEXT NOT NULL,
    permissions TEXT[], -- ['read:esg', 'read:analytics', etc.]
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ
);

-- Enable RLS
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE org_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;

-- Policies for organizations
CREATE POLICY "Users can view orgs they are members of" ON organizations
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM org_members 
            WHERE org_members.org_id = organizations.id 
            AND org_members.user_id = auth.uid()
        )
    );

CREATE POLICY "Admins can update their orgs" ON organizations
    FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM org_members 
            WHERE org_members.org_id = organizations.id 
            AND org_members.user_id = auth.uid() 
            AND org_members.role = 'admin'
        )
    );

-- Policies for org_members
CREATE POLICY "Users can view members of their orgs" ON org_members
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM org_members AS me
            WHERE me.org_id = org_members.org_id 
            AND me.user_id = auth.uid()
        )
    );

CREATE POLICY "Admins can manage members" ON org_members
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM org_members AS me
            WHERE me.org_id = org_members.org_id 
            AND me.user_id = auth.uid() 
            AND me.role = 'admin'
        )
    );

-- Policies for api_keys
CREATE POLICY "Admins can manage API keys" ON api_keys
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM org_members 
            WHERE org_members.org_id = api_keys.org_id 
            AND org_members.user_id = auth.uid() 
            AND org_members.role = 'admin'
        )
    );
