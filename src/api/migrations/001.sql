CREATE TABLE tenants (id text PRIMARY KEY);
CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id text NOT NULL REFERENCES tenants,
    username text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('Viewer', 'Editor', 'Admin'))
);
CREATE TABLE invites (hash text PRIMARY KEY, tenant_id text NOT NULL REFERENCES tenants);
CREATE TABLE sessions (
    hash text PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE TABLE login_limits (
    bucket text PRIMARY KEY,
    started_at timestamptz NOT NULL,
    attempts integer NOT NULL
);
CREATE TABLE assets (
    id uuid PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES tenants,
    title text NOT NULL CHECK (length(title) BETWEEN 1 AND 150),
    object_key text NOT NULL UNIQUE,
    state text NOT NULL CHECK (state IN ('pending', 'ready', 'deleted')),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE audit_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES tenants,
    actor uuid NOT NULL,
    target uuid,
    operation text NOT NULL,
    outcome text NOT NULL CHECK (outcome IN ('allowed', 'denied')),
    occurred_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
CREATE POLICY auth_users ON users FOR ALL TO lab_auth USING (true);
GRANT SELECT, INSERT ON users TO lab_auth;
GRANT SELECT (id, tenant_id, username, role), UPDATE (role) ON users TO lab_app;
GRANT SELECT, DELETE ON invites TO lab_auth;
GRANT SELECT, INSERT, DELETE ON sessions TO lab_auth;
GRANT SELECT, INSERT, UPDATE, DELETE ON login_limits TO lab_auth;
GRANT SELECT, INSERT, UPDATE, DELETE ON assets TO lab_app;
GRANT SELECT, INSERT ON audit_events TO lab_app;

ALTER TABLE assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_users ON users TO lab_app
    USING (tenant_id = current_setting('lab.tenant', true))
    WITH CHECK (tenant_id = current_setting('lab.tenant', true));
CREATE POLICY tenant_assets ON assets TO lab_app
    USING (tenant_id = current_setting('lab.tenant', true))
    WITH CHECK (tenant_id = current_setting('lab.tenant', true));
CREATE POLICY tenant_audit ON audit_events TO lab_app
    USING (tenant_id = current_setting('lab.tenant', true))
    WITH CHECK (tenant_id = current_setting('lab.tenant', true));
