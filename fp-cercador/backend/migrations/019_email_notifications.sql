-- Migration 019: preferència global d'emails automàtics (Pla 053)
-- 1 = rep els avisos automàtics (alertes de graus, seguiment de centres, alertes de cursos FPO
-- i d'entitats SEPE); 0 = cap. Els emails de verificació i de contrasenya s'envien sempre.
-- DEFAULT 1: és el comportament d'abans (opt-out).

ALTER TABLE users ADD COLUMN email_notifications INTEGER NOT NULL DEFAULT 1;

INSERT INTO schema_version (version) VALUES (19);
