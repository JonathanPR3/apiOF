-- Script de inicialización de base de datos
-- Este script se ejecuta automáticamente cuando se crea el contenedor MySQL
CREATE DATABASE IF NOT EXISTS vigilancia;
USE vigilancia;

-- Crear tablas
CREATE TABLE IF NOT EXISTS organizations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    cognito_sub VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100),
    mother_last_name VARCHAR(100),
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255),
    role ENUM('ADMIN','USER') DEFAULT 'USER',
    organization_id BIGINT NOT NULL,
    CONSTRAINT fk_user_organization FOREIGN KEY (organization_id) 
        REFERENCES organizations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cameras (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    alias VARCHAR(100),
    ip_address VARCHAR(50),
    port INT,
    username VARCHAR(100),
    organization_id BIGINT NOT NULL,
    CONSTRAINT fk_camera_organization FOREIGN KEY (organization_id) 
        REFERENCES organizations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS faces (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    organization_id BIGINT NOT NULL,
    user_id BIGINT NULL,
    s3_image_url VARCHAR(500),
    embedding TEXT,
    CONSTRAINT fk_face_organization FOREIGN KEY (organization_id) 
        REFERENCES organizations(id) ON DELETE CASCADE,
    CONSTRAINT fk_face_user FOREIGN KEY (user_id) 
        REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    camera_id BIGINT NOT NULL,
    organization_id BIGINT NOT NULL,
    s3_video_url VARCHAR(500),
    description TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confidence FLOAT,
    CONSTRAINT fk_incident_camera FOREIGN KEY (camera_id) 
        REFERENCES cameras(id) ON DELETE CASCADE,
    CONSTRAINT fk_incident_organization FOREIGN KEY (organization_id) 
        REFERENCES organizations(id) ON DELETE CASCADE
);

-- Crear índices para mejorar el rendimiento
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_organization ON users(organization_id);
CREATE INDEX idx_cameras_organization ON cameras(organization_id);
CREATE INDEX idx_faces_organization ON faces(organization_id);
CREATE INDEX idx_faces_user ON faces(user_id);
CREATE INDEX idx_incidents_camera ON incidents(camera_id);
CREATE INDEX idx_incidents_organization ON incidents(organization_id);
CREATE INDEX idx_incidents_timestamp ON incidents(timestamp);

-- Insertar organización de demostración
INSERT INTO organizations (name) VALUES ('Organización Demo');

-- Insertar usuario administrador de demostración
-- Password: admin123456
INSERT INTO users (cognito_sub, name, last_name, email, password_hash, role, organization_id)
VALUES (
    'admin_demo_001',
    'Administrador',
    'Demo',
    'admin@demo.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYfqAWZCMiG',  -- admin123456
    'ADMIN',
    1
);

-- Confirmar la creación
SELECT 'Base de datos inicializada correctamente' AS status;
