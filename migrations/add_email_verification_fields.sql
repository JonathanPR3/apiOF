-- Migration: Add email verification fields to users table
-- Date: 2025-01-05
-- Description: Adds fields for email verification with code

ALTER TABLE users
ADD COLUMN is_verified INT NOT NULL DEFAULT 0 COMMENT '0 = no verificado, 1 = verificado',
ADD COLUMN verification_code VARCHAR(10) NULL COMMENT 'Código de verificación de 6 dígitos',
ADD COLUMN verification_code_expires_at TIMESTAMP NULL COMMENT 'Fecha de expiración del código';

-- Crear índice para búsqueda rápida por código de verificación
CREATE INDEX idx_verification_code ON users(verification_code);

-- Los usuarios existentes se marcan como verificados por defecto
UPDATE users SET is_verified = 1 WHERE is_verified = 0;
