CREATE DATABASE IF NOT EXISTS studytracker;
USE studytracker;

CREATE TABLE IF NOT EXISTS study_sessions (
    id            INT UNSIGNED       NOT NULL AUTO_INCREMENT,
    subject       VARCHAR(100)       NOT NULL,
    topic         VARCHAR(200)       NOT NULL,
    duration_mins SMALLINT UNSIGNED  NOT NULL,
    notes         TEXT               NULL,
    session_date  DATE               NOT NULL,
    created_at    TIMESTAMP          NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    INDEX idx_session_date (session_date),
    INDEX idx_subject      (subject)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
