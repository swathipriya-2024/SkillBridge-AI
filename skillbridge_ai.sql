CREATE DATABASE skillbridge_ai;

USE skillbridge_ai;
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(15),
    password VARCHAR(255),
    role ENUM('jobseeker','employer')
);
USE skillbridge_ai;

CREATE TABLE jobs (
    job_id INT AUTO_INCREMENT PRIMARY KEY,
    employer_id INT,
    company_name VARCHAR(100),
    job_title VARCHAR(100),
    salary INT,
    location VARCHAR(100),
    contact_number VARCHAR(15),
    email VARCHAR(100),
    vacancies INT,
    experience_required VARCHAR(50),
    required_skills TEXT,
    FOREIGN KEY (employer_id) REFERENCES users(user_id)
);
USE skillbridge_ai;

CREATE TABLE job_seeker_profile (
    profile_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    expected_salary INT,
    preferred_location VARCHAR(100),
    skills TEXT,
    experience TEXT,
    FOREIGN KEY(user_id) REFERENCES users(user_id)
);
USE skillbridge_ai;

SELECT * FROM users;
USE skillbridge_ai;

SELECT * FROM jobs;
CREATE TABLE applications (
    application_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    job_id INT,
    status VARCHAR(30) NOT NULL DEFAULT 'Pending',
    applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
USE skillbridge_ai;

SELECT * FROM applications;

-- ==========================
-- LEARNING RESOURCES (Feature 3)
-- ==========================

CREATE TABLE courses (
    course_id INT AUTO_INCREMENT PRIMARY KEY,
    skill VARCHAR(100),
    course_title VARCHAR(255),
    youtube_url TEXT
);

INSERT INTO courses (skill, course_title, youtube_url) VALUES
('Customer Service', 'Customer Service Basics', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('English', 'Spoken English for Hospitality', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Housekeeping', 'Housekeeping Training', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Hotel Etiquette', 'Hotel Etiquette Training', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Communication', 'Workplace Communication Skills', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Cooking', 'Basic Culinary Skills', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Excel', 'Excel for Beginners', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
('Sales', 'Retail Sales Techniques', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ');

-- NOTE: main.py also auto-creates this table and seeds it on startup
-- if it doesn't exist yet, so running this block manually is optional.

-- ==========================
-- PERSONAL DETAILS (Feature 4)
-- ==========================
-- main.py auto-adds these columns on startup if missing; running
-- this manually is optional.

ALTER TABLE users ADD COLUMN date_of_birth DATE NULL;
ALTER TABLE users ADD COLUMN photo LONGTEXT NULL;
ALTER TABLE users ADD COLUMN qualification VARCHAR(255) NULL;


-- ==========================
-- PUBLIC FEEDBACK
-- ==========================
CREATE TABLE feedback (
    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    rating INT NOT NULL,
    emoji VARCHAR(30) NULL,
    comment TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
);
