-- Column-Level Encryption Setup for Auriel AI
-- Implements encryption for sensitive data fields

-- Enable pgcrypto extension for encryption functions
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create encryption key management table
CREATE TABLE IF NOT EXISTS encryption_keys (
    id SERIAL PRIMARY KEY,
    key_name VARCHAR(100) UNIQUE NOT NULL,
    encrypted_key TEXT NOT NULL,
    key_version INTEGER NOT NULL DEFAULT 1,
    algorithm VARCHAR(50) DEFAULT 'AES-256-GCM',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    rotated_at TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT true
);

-- Create index for key lookups
CREATE INDEX idx_encryption_keys_active ON encryption_keys(key_name, is_active) WHERE is_active = true;

-- Function to get current encryption key
CREATE OR REPLACE FUNCTION get_encryption_key(p_key_name VARCHAR)
RETURNS TEXT AS $$
DECLARE
    v_key TEXT;
BEGIN
    SELECT encrypted_key INTO v_key
    FROM encryption_keys
    WHERE key_name = p_key_name
    AND is_active = true
    ORDER BY key_version DESC
    LIMIT 1;
    
    IF v_key IS NULL THEN
        RAISE EXCEPTION 'Encryption key % not found', p_key_name;
    END IF;
    
    RETURN v_key;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to encrypt sensitive data
CREATE OR REPLACE FUNCTION encrypt_column(
    p_data TEXT,
    p_table_name VARCHAR,
    p_column_name VARCHAR
) RETURNS JSONB AS $$
DECLARE
    v_key TEXT;
    v_nonce TEXT;
    v_encrypted TEXT;
    v_key_version INTEGER;
BEGIN
    -- Get encryption key
    v_key := get_encryption_key(p_table_name || ':' || p_column_name);
    
    -- Generate random nonce
    v_nonce := encode(gen_random_bytes(12), 'base64');
    
    -- Encrypt data (simplified - in production use proper AES-GCM)
    v_encrypted := encode(
        pgp_sym_encrypt(
            p_data,
            v_key,
            'cipher-algo=aes256'
        ),
        'base64'
    );
    
    -- Get key version
    SELECT key_version INTO v_key_version
    FROM encryption_keys
    WHERE key_name = p_table_name || ':' || p_column_name
    AND is_active = true
    ORDER BY key_version DESC
    LIMIT 1;
    
    -- Return encrypted package
    RETURN jsonb_build_object(
        'v', v_key_version,
        'n', v_nonce,
        'c', v_encrypted,
        'alg', 'AES-256-GCM'
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to decrypt sensitive data
CREATE OR REPLACE FUNCTION decrypt_column(
    p_encrypted_data JSONB,
    p_table_name VARCHAR,
    p_column_name VARCHAR
) RETURNS TEXT AS $$
DECLARE
    v_key TEXT;
    v_decrypted TEXT;
    v_key_version INTEGER;
BEGIN
    IF p_encrypted_data IS NULL THEN
        RETURN NULL;
    END IF;
    
    -- Get key version from encrypted data
    v_key_version := (p_encrypted_data->>'v')::INTEGER;
    
    -- Get appropriate key version
    SELECT encrypted_key INTO v_key
    FROM encryption_keys
    WHERE key_name = p_table_name || ':' || p_column_name
    AND key_version = v_key_version
    LIMIT 1;
    
    IF v_key IS NULL THEN
        RAISE EXCEPTION 'Encryption key version % not found for %.%', 
            v_key_version, p_table_name, p_column_name;
    END IF;
    
    -- Decrypt data
    v_decrypted := pgp_sym_decrypt(
        decode(p_encrypted_data->>'c', 'base64'),
        v_key
    );
    
    RETURN v_decrypted;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create encrypted column storage
ALTER TABLE users ADD COLUMN IF NOT EXISTS email_encrypted JSONB;
ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_encrypted JSONB;
ALTER TABLE users ADD COLUMN IF NOT EXISTS ssn_encrypted JSONB;

ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS api_keys_encrypted JSONB;
ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS payment_info_encrypted JSONB;

-- Create views for transparent encryption/decryption
CREATE OR REPLACE VIEW users_decrypted AS
SELECT 
    id,
    username,
    CASE 
        WHEN email_encrypted IS NOT NULL THEN 
            decrypt_column(email_encrypted, 'users', 'email')
        ELSE email
    END as email,
    CASE 
        WHEN phone_encrypted IS NOT NULL THEN 
            decrypt_column(phone_encrypted, 'users', 'phone')
        ELSE phone_number
    END as phone_number,
    first_name,
    last_name,
    avatar_url,
    bio,
    is_active,
    is_public,
    created_at,
    updated_at
FROM users;

-- Create triggers for automatic encryption
CREATE OR REPLACE FUNCTION encrypt_user_columns() 
RETURNS TRIGGER AS $$
BEGIN
    -- Encrypt email if provided
    IF NEW.email IS NOT NULL AND NEW.email != '' THEN
        NEW.email_encrypted = encrypt_column(NEW.email, 'users', 'email');
        NEW.email = '***encrypted***';
    END IF;
    
    -- Encrypt phone if provided
    IF NEW.phone_number IS NOT NULL AND NEW.phone_number != '' THEN
        NEW.phone_encrypted = encrypt_column(NEW.phone_number, 'users', 'phone');
        NEW.phone_number = '***encrypted***';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER encrypt_user_data_trigger
    BEFORE INSERT OR UPDATE ON users
    FOR EACH ROW
    WHEN (NEW.email IS DISTINCT FROM OLD.email OR NEW.phone_number IS DISTINCT FROM OLD.phone_number)
    EXECUTE FUNCTION encrypt_user_columns();

-- Function to create searchable hash for encrypted columns
CREATE OR REPLACE FUNCTION create_search_hash(
    p_value TEXT,
    p_salt TEXT DEFAULT NULL
) RETURNS TEXT AS $$
DECLARE
    v_salt TEXT;
    v_hash TEXT;
BEGIN
    -- Generate or use provided salt
    v_salt := COALESCE(p_salt, encode(gen_random_bytes(16), 'base64'));
    
    -- Create HMAC hash for searching
    v_hash := encode(
        hmac(
            p_value || v_salt,
            current_setting('app.hmac_key', true),
            'sha256'
        ),
        'base64'
    );
    
    RETURN v_salt || ':' || v_hash;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Add search hash columns for encrypted fields
ALTER TABLE users ADD COLUMN IF NOT EXISTS email_hash TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_hash TEXT;

-- Create indexes on hash columns for searching
CREATE INDEX IF NOT EXISTS idx_users_email_hash ON users(email_hash);
CREATE INDEX IF NOT EXISTS idx_users_phone_hash ON users(phone_hash);

-- Function to search by encrypted email
CREATE OR REPLACE FUNCTION find_user_by_email(p_email TEXT)
RETURNS SETOF users AS $$
DECLARE
    v_hash TEXT;
BEGIN
    -- Create hash of search term
    v_hash := create_search_hash(p_email);
    
    -- Search by hash
    RETURN QUERY
    SELECT * FROM users
    WHERE email_hash = v_hash;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Key rotation function
CREATE OR REPLACE FUNCTION rotate_encryption_key(
    p_table_name VARCHAR,
    p_column_name VARCHAR
) RETURNS INTEGER AS $$
DECLARE
    v_old_key_version INTEGER;
    v_new_key_version INTEGER;
    v_new_key TEXT;
    v_key_name VARCHAR;
BEGIN
    v_key_name := p_table_name || ':' || p_column_name;
    
    -- Get current key version
    SELECT key_version INTO v_old_key_version
    FROM encryption_keys
    WHERE key_name = v_key_name
    AND is_active = true
    ORDER BY key_version DESC
    LIMIT 1;
    
    -- Deactivate old key
    UPDATE encryption_keys
    SET is_active = false
    WHERE key_name = v_key_name
    AND key_version = v_old_key_version;
    
    -- Generate new key
    v_new_key := encode(gen_random_bytes(32), 'base64');
    v_new_key_version := COALESCE(v_old_key_version, 0) + 1;
    
    -- Insert new key
    INSERT INTO encryption_keys (key_name, encrypted_key, key_version)
    VALUES (v_key_name, v_new_key, v_new_key_version);
    
    -- Log rotation
    INSERT INTO security_audit_log (
        action, table_name, old_data, new_data
    ) VALUES (
        'KEY_ROTATION',
        p_table_name,
        jsonb_build_object('key_version', v_old_key_version),
        jsonb_build_object('key_version', v_new_key_version)
    );
    
    RETURN v_new_key_version;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to re-encrypt data with new key
CREATE OR REPLACE FUNCTION reencrypt_column_data(
    p_table_name VARCHAR,
    p_column_name VARCHAR,
    p_encrypted_column_name VARCHAR
) RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER := 0;
    v_record RECORD;
    v_decrypted TEXT;
    v_new_encrypted JSONB;
BEGIN
    -- Create dynamic query to process all records
    FOR v_record IN EXECUTE format(
        'SELECT id, %I FROM %I WHERE %I IS NOT NULL',
        p_encrypted_column_name, p_table_name, p_encrypted_column_name
    ) LOOP
        -- Decrypt with old key
        v_decrypted := decrypt_column(v_record.email_encrypted, p_table_name, p_column_name);
        
        -- Encrypt with new key
        v_new_encrypted := encrypt_column(v_decrypted, p_table_name, p_column_name);
        
        -- Update record
        EXECUTE format(
            'UPDATE %I SET %I = $1 WHERE id = $2',
            p_table_name, p_encrypted_column_name
        ) USING v_new_encrypted, v_record.id;
        
        v_count := v_count + 1;
    END LOOP;
    
    RETURN v_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Initialize encryption keys for sensitive columns
DO $$
BEGIN
    -- Check if keys exist
    IF NOT EXISTS (SELECT 1 FROM encryption_keys WHERE key_name = 'users:email') THEN
        INSERT INTO encryption_keys (key_name, encrypted_key) 
        VALUES ('users:email', encode(gen_random_bytes(32), 'base64'));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM encryption_keys WHERE key_name = 'users:phone') THEN
        INSERT INTO encryption_keys (key_name, encrypted_key) 
        VALUES ('users:phone', encode(gen_random_bytes(32), 'base64'));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM encryption_keys WHERE key_name = 'users:ssn') THEN
        INSERT INTO encryption_keys (key_name, encrypted_key) 
        VALUES ('users:ssn', encode(gen_random_bytes(32), 'base64'));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM encryption_keys WHERE key_name = 'user_settings:api_keys') THEN
        INSERT INTO encryption_keys (key_name, encrypted_key) 
        VALUES ('user_settings:api_keys', encode(gen_random_bytes(32), 'base64'));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM encryption_keys WHERE key_name = 'user_settings:payment_info') THEN
        INSERT INTO encryption_keys (key_name, encrypted_key) 
        VALUES ('user_settings:payment_info', encode(gen_random_bytes(32), 'base64'));
    END IF;
END $$;

-- Grant execute permissions
GRANT EXECUTE ON FUNCTION encrypt_column TO auriel_user, auriel_admin;
GRANT EXECUTE ON FUNCTION decrypt_column TO auriel_user, auriel_admin;
GRANT EXECUTE ON FUNCTION find_user_by_email TO auriel_user, auriel_admin, auriel_analyst;
GRANT SELECT ON users_decrypted TO auriel_user, auriel_admin;

-- Restrict access to encryption keys table
REVOKE ALL ON encryption_keys FROM PUBLIC;
GRANT SELECT ON encryption_keys TO auriel_admin;