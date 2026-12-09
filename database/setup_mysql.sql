-- ============================================================
-- Legal Bridge - MySQL database setup
-- Run once as the MySQL root user:
--   mysql -u root -p < database/setup_mysql.sql
-- Then put the same user/password into your .env file.
-- Django migrations create all the tables (python manage.py migrate).
-- ============================================================

CREATE DATABASE IF NOT EXISTS legal_bridge_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Dedicated application user (recommended instead of root).
-- Change the password below, and use the same value for DB_PASSWORD in .env.
CREATE USER IF NOT EXISTS 'legalbridge'@'localhost' IDENTIFIED BY 'ChangeMe_LegalBridge#2026';
GRANT ALL PRIVILEGES ON legal_bridge_db.* TO 'legalbridge'@'localhost';

-- Needed so `python manage.py test` can create/drop its test database.
GRANT ALL PRIVILEGES ON test_legal_bridge_db.* TO 'legalbridge'@'localhost';

FLUSH PRIVILEGES;
