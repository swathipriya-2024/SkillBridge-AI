from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_connection
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv

# Always load the .env file that sits next to this main.py file.
# override=True prevents an old/empty Windows environment variable from hiding
# the value saved in Backend/.env.
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

try:
    from google import genai
except ImportError:
    genai = None
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_gemini_config():
    """Reload Backend/.env and return the current Gemini configuration.

    Reloading here means the server can detect a key saved after the server was
    started, and avoids stale module-level environment values.
    """
    load_dotenv(dotenv_path=ENV_FILE, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip() or "gemini-3.6-flash"
    return api_key, model_name


def gemini_is_configured():
    api_key, _ = get_gemini_config()
    return bool(genai and api_key)


def create_gemini_client():
    api_key, _ = get_gemini_config()
    if genai is None or not api_key:
        return None
    return genai.Client(api_key=api_key)


@app.on_event("startup")
def ensure_database_columns():
    """Add ownership and application-status fields for existing databases."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SHOW COLUMNS FROM jobs LIKE 'employer_id'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE jobs ADD COLUMN employer_id INT NULL")

        cursor.execute("""
            UPDATE jobs j
            JOIN users u ON LOWER(j.email) = LOWER(u.email)
            SET j.employer_id = u.user_id
            WHERE j.employer_id IS NULL AND u.role = 'employer'
        """)

        cursor.execute("SHOW COLUMNS FROM applications LIKE 'status'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE applications ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'Pending'")
        for col, sql in [
            ('interview_score', "ALTER TABLE applications ADD COLUMN interview_score INT NULL"),
            ('interview_language', "ALTER TABLE applications ADD COLUMN interview_language VARCHAR(30) NULL"),
            ('interview_summary', "ALTER TABLE applications ADD COLUMN interview_summary TEXT NULL"),
            ('job_title_snapshot', "ALTER TABLE applications ADD COLUMN job_title_snapshot VARCHAR(255) NULL"),
            ('company_name_snapshot', "ALTER TABLE applications ADD COLUMN company_name_snapshot VARCHAR(255) NULL")
        ]:
            cursor.execute(f"SHOW COLUMNS FROM applications LIKE '{col}'")
            if cursor.fetchone() is None: cursor.execute(sql)

        # ---- Learning Resources (Feature 3) ----
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                course_id INT AUTO_INCREMENT PRIMARY KEY,
                skill VARCHAR(100),
                course_title VARCHAR(255),
                youtube_url TEXT
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM courses")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO courses (skill, course_title, youtube_url)
                VALUES (%s, %s, %s)
                """,
                [
                    ("Customer Service", "Customer Service Basics", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("English", "Spoken English for Hospitality", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Housekeeping", "Housekeeping Training", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Hotel Etiquette", "Hotel Etiquette Training", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Communication", "Workplace Communication Skills", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Cooking", "Basic Culinary Skills", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Excel", "Excel for Beginners", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                    ("Sales", "Retail Sales Techniques", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
                ],
            )

        # ---- Personal Details (Feature 4) ----
        cursor.execute("SHOW COLUMNS FROM users LIKE 'date_of_birth'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE users ADD COLUMN date_of_birth DATE NULL")

        cursor.execute("SHOW COLUMNS FROM users LIKE 'photo'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE users ADD COLUMN photo LONGTEXT NULL")

        cursor.execute("SHOW COLUMNS FROM users LIKE 'qualification'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE users ADD COLUMN qualification VARCHAR(255) NULL")

        for col, sql in [
            ('resume_url', "ALTER TABLE users ADD COLUMN resume_url TEXT NULL"),
            ('linkedin_url', "ALTER TABLE users ADD COLUMN linkedin_url TEXT NULL"),
            ('github_url', "ALTER TABLE users ADD COLUMN github_url TEXT NULL"),
        ]:
            cursor.execute(f"SHOW COLUMNS FROM users LIKE '{col}'")
            if cursor.fetchone() is None:
                cursor.execute(sql)

        # ---- Public Feedback ----
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                rating INT NOT NULL,
                emoji VARCHAR(30) NULL,
                comment TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        cursor.close()
        conn.close()



class FeedbackRequest(BaseModel):
    user_id: Optional[int] = None
    rating: int
    emoji: Optional[str] = None
    comment: Optional[str] = None


@app.post("/feedback")
def add_feedback(feedback: FeedbackRequest):
    conn = None
    cursor = None
    try:
        # Keep this check here as well as startup so feedback still works if
        # the backend is started against an older database.
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                rating INT NOT NULL,
                emoji VARCHAR(30) NULL,
                comment TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "INSERT INTO feedback (user_id, rating, emoji, comment) VALUES (%s, %s, %s, %s)",
            (feedback.user_id, feedback.rating, feedback.emoji, feedback.comment),
        )
        conn.commit()
        return {"message": "Thank you for your feedback!"}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=f"Unable to save feedback: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.get("/feedback")
def get_feedback():
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                rating INT NOT NULL,
                emoji VARCHAR(30) NULL,
                comment TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.execute("""
            SELECT f.feedback_id, f.rating, f.emoji, f.comment, f.created_at,
                   COALESCE(u.full_name, 'SkillBridge User') AS full_name
            FROM feedback f
            LEFT JOIN users u ON f.user_id = u.user_id
            ORDER BY f.created_at DESC
        """)
        return cursor.fetchall()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unable to load feedback: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

class ChatRequest(BaseModel):
    message: str

def local_career_reply(message: str) -> str:
    """Intent-aware fallback used when the external AI provider is unavailable.
    It deliberately returns different, useful answers for common career and
    conversational questions instead of one generic response for everything.
    """
    original = message.strip()
    q = re.sub(r"\s+", " ", original.lower())

    if not q:
        return "Please type a question and I will help you."

    # Small talk
    if re.search(r"\b(how are you|how r you|how're you)\b", q):
        return "I'm doing well, thank you! 😊 I'm ready to help you with your career, jobs, resume, skills, or interviews. How are you doing?"
    if re.search(r"\b(hi|hello|hey|good morning|good afternoon|good evening)\b", q):
        return "Hello! 👋 Nice to meet you. What would you like help with today—finding a job, improving your resume, learning skills, or preparing for an interview?"
    if re.search(r"\b(thanks|thank you|thx)\b", q):
        return "You're welcome! 😊 If you have another question about your job search or career, just ask me."
    if re.search(r"\b(bye|goodbye|see you)\b", q):
        return "Goodbye! 👋 Best of luck with your career journey. Come back anytime you need help."

    # Resume and applications
    if any(word in q for word in ["resume", "résumé", "cv"]):
        return "For a stronger resume, use this order: contact details, short professional summary, key skills, experience, education, and relevant projects/certifications. Use action words such as 'managed', 'created', and 'improved', and tailor your skills to the job. If you paste your resume text here, I can suggest specific improvements."
    if "cover letter" in q:
        return "A good cover letter should have three short parts: why you want the role, why your skills match it, and a confident closing asking for consideration. Mention the company and job title by name. Tell me the job title and your experience, and I can help you draft the content."
    if any(word in q for word in ["apply", "application", "applied"]):
        return "Before applying, check that your profile is complete, match your skills to the job requirements, and use an updated resume. After applying, track the application status and prepare for a possible interview. If you tell me the role, I can suggest what to highlight."

    # Interview preparation
    if any(word in q for word in ["interview", "hr round", "mock interview"]):
        return "For an interview, prepare a 30-second introduction, study the company and job description, and prepare examples using STAR: Situation, Task, Action, Result. Also practice answers for 'Tell me about yourself', your strengths, weaknesses, and why you want the role."
    if "tell me about yourself" in q:
        return "A simple structure is: 1) who you are professionally, 2) your relevant skills or experience, and 3) why you want this opportunity. Keep it focused on the job and aim for about 30–60 seconds."
    if "strength" in q:
        return "Choose 2–3 strengths that match the job, such as communication, problem-solving, teamwork, or attention to detail. Give one real example showing the strength instead of only listing it."
    if "weakness" in q:
        return "Pick a genuine but manageable weakness, explain what you are doing to improve it, and avoid saying something that is essential to the job. For example: 'I used to spend too long perfecting small details, so I now set time limits and priorities.'"

    # Job search and career planning
    if any(phrase in q for phrase in ["find a job", "get a job", "job search", "looking for job", "looking for a job"]):
        return "To improve your job search: complete your profile, search for roles matching your skills, tailor your resume for each role, apply consistently, and follow up on suitable opportunities. You can tell me your skills and preferred role, and I can suggest a job-search plan."
    if any(word in q for word in ["career", "career path", "which job", "which career"]):
        return "I can help you choose a career path by comparing your skills, interests, education, and experience with possible roles. Tell me what you enjoy doing, your current skills, and any job you are considering, and I will help you narrow it down."
    if "salary" in q or "pay" in q:
        return "Salary depends on the role, location, experience, and skills. Compare the job requirements with your experience, research the typical range for your city and role, and be ready to explain the value you bring. Tell me the job title and location for more focused guidance."

    # Skills and learning
    if any(word in q for word in ["skill", "skills", "learn", "course", "training", "improve myself"]):
        return "Start by choosing your target role, then identify the 3–5 skills employers commonly ask for. Learn one skill at a time, practice it through small tasks or projects, and add measurable examples to your resume. Tell me your target job and I can suggest a learning path."

    # Direct questions about common topics
    if any(word in q for word in ["fresher", "beginner", "no experience"]):
        return "If you are a fresher, focus on transferable skills, education, projects, internships, volunteering, and certifications. Your resume should show what you can do, even if you do not yet have full-time work experience."
    if any(word in q for word in ["linkedin", "profile"]):
        return "For a strong professional profile, use a clear headline, short summary, relevant skills, education, experience/projects, and an updated photo if appropriate. Keep the information consistent with your resume."

    # A useful dynamic answer for unknown questions rather than repeating one stock sentence.
    words = re.findall(r"[a-zA-Z0-9']+", original)
    topic = " ".join(words[:8])
    return (
        f"I understand you're asking about: “{topic}”. I can give more useful guidance if you share a little context, such as your target job, current skills, experience, or the exact problem you're facing. "
        "For example, you can ask: 'How can I improve my resume for a sales job?' or 'How should I prepare for a customer service interview?'"
    )

@app.get("/health")
def health():
    return {
        "status": "ok",
        "ai_provider": "gemini" if gemini_is_configured() else "built-in assistant",
    }

@app.post("/chat")
async def chat(data: ChatRequest):
    message = data.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # Use Gemini when it is correctly configured. If it is unavailable or fails,
    # return a helpful built-in response instead of making the chat look broken.
    if gemini_is_configured():
        try:
            client, model_name = _require_ai()
            prompt = f"""You are SkillBridge AI, a helpful career assistant.
Answer clearly and safely. Help with jobs, careers, skills, resumes and interviews.
Use short practical steps when useful.

User question: {message}
"""
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            reply = (getattr(response, "text", None) or "").strip()
            if reply:
                return {"reply": reply, "provider": "gemini"}
        except Exception as e:
            print(f"Gemini chat failed, using built-in fallback: {_safe_ai_error(e)}")

    return {"reply": local_career_reply(message), "provider": "built-in"}

# ==========================
# MODELS
# ==========================

class User(BaseModel):
    full_name: str
    email: str
    phone: str
    password: str
    role: str


class Login(BaseModel):
    email: str
    password: str


class Job(BaseModel):
    employer_id: int
    company_name: str
    job_title: str
    salary: int
    location: str
    contact_number: str
    email: str
    vacancies: int
    experience_required: str
    required_skills: str
    
class Application(BaseModel):
    user_id: int
    job_id: int
    interview_score: Optional[int] = None
    interview_language: Optional[str] = None
    interview_summary: Optional[str] = None


class ApplicationStatusUpdate(BaseModel):
    employer_id: int
    status: str


class PasswordReset(BaseModel):
    email: str
    new_password: str


class PersonalDetails(BaseModel):
    full_name: str
    email: str
    date_of_birth: Optional[str] = None
    photo: Optional[str] = None
    qualification: Optional[str] = None
    resume_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None



class InterviewRequest(BaseModel):
    job_id: int
    language: str


@app.get('/ai/status')
def ai_status():
    # Safe diagnostic endpoint: never exposes the API key.
    api_key, model_name = get_gemini_config()
    return {
        "configured": bool(api_key),
        "package_installed": genai is not None,
        "model": model_name,
        "env_file": str(ENV_FILE)
    }


def _require_ai():
    api_key, model_name = get_gemini_config()
    if genai is None:
        raise HTTPException(
            status_code=503,
            detail="AI Interview is unavailable because the Google GenAI package is not installed. Run: pip install -r requirements.txt"
        )
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail=f"AI Interview is unavailable because no GEMINI_API_KEY was found in {ENV_FILE}. Save the key in Backend/.env and try again."
        )
    try:
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"AI Interview could not create the Gemini client: {str(exc)[:300]}"
        )
    return client, model_name


def _safe_ai_error(exc):
    msg = str(exc).strip() or exc.__class__.__name__
    api_key, _ = get_gemini_config()
    if api_key:
        msg = msg.replace(api_key, "[hidden]")
    return msg[:500]


def _generate_with_retry(model_name, prompt, attempts=4):
    """Retry transient Gemini network/TLS failures.

    Each retry creates a fresh client because errors such as
    SSL: UNEXPECTED_EOF_WHILE_READING can leave the previous connection unusable.
    """
    last_error = None

    for attempt in range(attempts):
        try:
            api_key, current_model = get_gemini_config()
            if not api_key:
                raise RuntimeError("GEMINI_API_KEY is missing")

            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=current_model or model_name,
                contents=prompt
            )
            generated_text = (getattr(response, "text", None) or "").strip()
            if not generated_text:
                raise RuntimeError("Gemini returned an empty response")
            return generated_text

        except Exception as exc:
            last_error = exc
            message = str(exc).lower()

            transient = any(token in message for token in (
                "unexpected_eof",
                "eof occurred in violation of protocol",
                "ssl",
                "tls",
                "connection reset",
                "connection aborted",
                "connection closed",
                "temporarily unavailable",
                "timeout",
                "timed out",
                "503",
                "429"
            ))

            if not transient or attempt == attempts - 1:
                break

            # Short exponential backoff: 1s, 2s, 4s.
            time.sleep(2 ** attempt)

    raise last_error or RuntimeError("Gemini request failed")


@app.post('/interview/questions')
def generate_interview_questions(request: InterviewRequest):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            'SELECT job_title, required_skills, experience_required FROM jobs WHERE job_id=%s',
            (request.job_id,)
        )
        job = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if not job:
        raise HTTPException(status_code=404, detail='Job not found')

    client, model_name = _require_ai()
    prompt = (
        "You are an AI interviewer. Create exactly 5 UNIQUE practical interview questions for this exact job. "
        f"Job title: {job['job_title']}. "
        f"Required skills: {job.get('required_skills') or 'Not provided'}. "
        f"Experience: {job.get('experience_required') or 'Not provided'}. "
        f"Selected language: {request.language}. "
        "Return ONLY 5 questions, one per line. Every word must be in the selected language. "
        "No translations, numbering, headings, generic questions, or explanations. "
        "Make every question specific to this exact job."
    )
    try:
        # Retry transient SSL/network failures automatically.
        generated_text = _generate_with_retry(model_name, prompt, attempts=4)
        questions = [
            re.sub(r'^\s*(?:\d+[.)-]|[-•])\s*', '', line).strip()
            for line in generated_text.splitlines()
            if line.strip()
        ]
        if len(questions) < 5:
            raise ValueError("Gemini did not return five valid questions")
        return {
            'job_title': job['job_title'],
            'questions': questions[:5],
            'source': 'ai'
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="AI Interview could not reach Gemini after automatic retries. Please check your internet connection and try again. Technical detail: " + _safe_ai_error(exc)
        )

# ==========================
# HOME
# ==========================

@app.get("/")
def home():
    return {"message": "SkillBridge AI Backend Running"}


# ==========================
# REGISTER
# ==========================

@app.post("/register")
def register(user: User):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO users
    (full_name,email,phone,password,role)
    VALUES (%s,%s,%s,%s,%s)
    """

    values = (
        user.full_name,
        user.email,
        user.phone,
        user.password,
        user.role
    )

    cursor.execute(query, values)

    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "User Registered Successfully"}


# ==========================
# FORGOT / RESET PASSWORD
# ==========================

@app.post("/reset-password")
def reset_password(data: PasswordReset):
    """
    Resets the password directly for the given email, no existence
    check beforehand.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE users SET password=%s WHERE email=%s",
        (data.new_password, data.email)
    )
    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "Password reset successful. You can now log in with your new password."}


# ==========================
# LOGIN
# ==========================

@app.post("/login")
def login(user: Login):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
    SELECT * FROM users
    WHERE email=%s AND password=%s
    """

    cursor.execute(
        query,
        (user.email, user.password)
    )

    result = cursor.fetchone()

    cursor.close()
    conn.close()

    if result:
        return {
            "message": "Login Successful",
            "user": result
        }

    return {
        "message": "Invalid Email or Password"
    }


# ==========================
# ADD JOB
# ==========================

@app.post("/add-job")
def add_job(job: Job):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO jobs
    (
    employer_id,
    company_name,
    job_title,
    salary,
    location,
    contact_number,
    email,
    vacancies,
    experience_required,
    required_skills
    )
    VALUES
    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    values = (
        job.employer_id,
        job.company_name,
        job.job_title,
        job.salary,
        job.location,
        job.contact_number,
        job.email,
        job.vacancies,
        job.experience_required,
        job.required_skills
    )

    cursor.execute(query, values)

    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "Job Added Successfully"}
@app.post("/apply-job")
def apply_job(application: Application):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO applications
    (user_id, job_id, interview_score, interview_language, interview_summary,
     job_title_snapshot, company_name_snapshot)
    SELECT %s, j.job_id, %s, %s, %s, j.job_title, j.company_name
    FROM jobs j
    WHERE j.job_id = %s
    """

    cursor.execute(
        query,
        (
            application.user_id,
            application.interview_score,
            application.interview_language,
            application.interview_summary,
            application.job_id
        )
    )

    if cursor.rowcount != 1:
        conn.rollback()
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")

    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "Application Submitted Successfully"}

# ==========================
# VIEW JOBS
# ==========================
@app.get("/courses")
def get_courses():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM courses")
    courses = cursor.fetchall()
    cursor.close()
    conn.close()
    return courses


@app.get("/jobs")
def get_jobs():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = "SELECT * FROM jobs"
    cursor.execute(query)

    jobs = cursor.fetchall()

    cursor.close()
    conn.close()

    return jobs

@app.get("/employer/{employer_id}/jobs")
def get_employer_jobs(employer_id: int):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM jobs WHERE employer_id=%s ORDER BY job_id DESC",
        (employer_id,)
    )
    jobs = cursor.fetchall()

    cursor.close()
    conn.close()

    return jobs

@app.get("/employer/{employer_id}/applications")
def get_employer_applications(employer_id: int):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
    SELECT
        a.application_id,
        a.status,
        a.interview_score,
        a.interview_language,
        a.interview_summary,
        u.full_name,
        u.email,
        u.phone,
        u.date_of_birth,
        u.photo,
        u.qualification,
        u.resume_url,
        u.linkedin_url,
        u.github_url,
        j.job_title,
        j.company_name
    FROM applications a
    JOIN users u
        ON a.user_id = u.user_id
    JOIN jobs j
        ON a.job_id = j.job_id
    WHERE j.employer_id = %s
    ORDER BY COALESCE(a.interview_score, -1) DESC, a.application_id DESC
""", (employer_id,))

    applications = cursor.fetchall()

    cursor.close()
    conn.close()

    return applications


@app.put("/employer/applications/{application_id}/status")
def update_application_status(application_id: int, update: ApplicationStatusUpdate):
    """Select/reject an applicant and keep vacancies and job posts in sync."""

    if update.status not in {"Selected", "Not Selected"}:
        raise HTTPException(status_code=400, detail="Invalid application status")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        # Lock the application and its job so two employer clicks cannot use
        # the same vacancy count at the same time.
        cursor.execute("""
            SELECT a.application_id, a.job_id, j.vacancies
            FROM applications AS a
            INNER JOIN jobs AS j ON j.job_id = a.job_id
            WHERE a.application_id=%s
              AND j.employer_id=%s
            FOR UPDATE
        """, (application_id, update.employer_id))
        row = cursor.fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Application or job was not found. Refresh the employer page."
            )

        job_id = int(row["job_id"])
        current_vacancies = int(row["vacancies"] or 0)

        # Reject: keep the application so the job seeker can see the formal
        # decision message. The job seeker removes it after clicking OK.
        if update.status == "Not Selected":
            cursor.execute(
                "UPDATE applications SET status=%s WHERE application_id=%s",
                ("Not Selected", application_id)
            )
            if cursor.rowcount != 1:
                raise HTTPException(status_code=500, detail="Application status was not updated")

            conn.commit()
            return {
                "message": "Candidate has been marked not selected. The applicant will be notified.",
                "status": "Not Selected",
                "vacancies_remaining": current_vacancies,
                "job_deleted": False
            }

        # Select: exactly one vacancy must be consumed.
        if current_vacancies <= 0:
            raise HTTPException(
                status_code=400,
                detail="No vacancies are available for this job"
            )

        # Keep the application row and mark it Selected. This is important:
        # the job seeker must receive the decision before the application is
        # removed from their page after they click OK.
        cursor.execute(
            "UPDATE applications SET status=%s WHERE application_id=%s",
            ("Selected", application_id)
        )
        if cursor.rowcount != 1:
            raise HTTPException(status_code=500, detail="Application status was not updated")

        # Atomic decrement in the database.
        cursor.execute("""
            UPDATE jobs
            SET vacancies = vacancies - 1
            WHERE job_id=%s
              AND employer_id=%s
              AND vacancies > 0
        """, (job_id, update.employer_id))

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Vacancy could not be decremented. Please refresh and try again."
            )

        # Read the real value after UPDATE, rather than relying on a frontend value.
        cursor.execute("""
            SELECT vacancies
            FROM jobs
            WHERE job_id=%s AND employer_id=%s
            FOR UPDATE
        """, (job_id, update.employer_id))
        updated_job = cursor.fetchone()

        if not updated_job:
            raise HTTPException(status_code=500, detail="Job disappeared unexpectedly")

        remaining = int(updated_job["vacancies"] or 0)
        job_deleted = False

        # When the final vacancy is filled, remove the job post itself.
        # Do NOT delete its application rows: applicants need those rows to
        # receive their Selected / Not Selected decision on the job-seeker page.
        if remaining == 0:
            cursor.execute(
                "DELETE FROM jobs WHERE job_id=%s AND employer_id=%s",
                (job_id, update.employer_id)
            )
            if cursor.rowcount != 1:
                raise HTTPException(status_code=500, detail="Job could not be removed after vacancies reached zero")
            job_deleted = True

        conn.commit()

        return {
            "message": (
                "Candidate selected. Vacancy decreased to "
                f"{remaining}."
                if not job_deleted
                else "Candidate selected. Vacancy reached 0, so the job post was removed automatically."
            ),
            "status": "Selected",
            "vacancies_remaining": remaining,
            "job_deleted": job_deleted
        }

    except HTTPException:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Could not update application and vacancy: {str(exc)}"
        )
    finally:
        cursor.close()
        conn.close()


@app.put("/jobseeker/{user_id}/personal-details")
def update_personal_details(user_id: int, details: PersonalDetails):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT user_id FROM users WHERE user_id=%s", (user_id,))
    if cursor.fetchone() is None:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    dob_value = details.date_of_birth.strip() if details.date_of_birth else None
    dob_value = dob_value if dob_value else None

    cursor.execute(
        """
        UPDATE users
        SET full_name=%s,
            email=%s,
            date_of_birth=%s,
            photo=%s,
            qualification=%s,
            resume_url=%s,
            linkedin_url=%s,
            github_url=%s
        WHERE user_id=%s
        """,
        (
            details.full_name,
            details.email,
            dob_value,
            details.photo,
            details.qualification,
            (details.resume_url or "").strip() or None,
            (details.linkedin_url or "").strip() or None,
            (details.github_url or "").strip() or None,
            user_id,
        ),
    )
    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "Personal details updated successfully"}


@app.get("/jobseeker/{user_id}/applications")
def get_jobseeker_applications(user_id: int):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            a.application_id,
            a.status,
            COALESCE(a.job_title_snapshot, j.job_title) AS job_title,
            COALESCE(a.company_name_snapshot, j.company_name) AS company_name
        FROM applications a
        LEFT JOIN jobs j ON a.job_id = j.job_id
        WHERE a.user_id = %s
        ORDER BY a.application_id DESC
    """, (user_id,))
    applications = cursor.fetchall()

    cursor.close()
    conn.close()

    return applications

@app.delete("/jobseeker/applications/{application_id}")
def delete_jobseeker_application(application_id: int, user_id: int):
    """
    Lets a job seeker acknowledge and remove an application from their view.
    Because there is a single shared 'applications' row per application,
    deleting it here also removes it from the employer's applications list.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM applications WHERE application_id=%s AND user_id=%s",
        (application_id, user_id)
    )
    deleted_count = cursor.rowcount

    conn.commit()

    cursor.close()
    conn.close()

    if deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Application not found for this user"
        )

    return {"message": "Application removed"}


@app.delete("/delete-job/{job_id}")
def delete_job(job_id: int, employer_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM jobs WHERE job_id=%s AND employer_id=%s",
        (job_id, employer_id)
    )
    deleted_count = cursor.rowcount

    conn.commit()

    cursor.close()
    conn.close()

    if deleted_count == 0:
        raise HTTPException(status_code=404, detail="Job not found for this employer")

    return {"message": "Deleted Successfully"}
    


@app.put("/update-job/{job_id}")
def update_job(job_id: int, job: Job):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE jobs
        SET company_name=%s,
            job_title=%s,
            salary=%s,
            location=%s,
            contact_number=%s,
            email=%s,
            vacancies=%s,
            experience_required=%s,
            required_skills=%s
        WHERE job_id=%s AND employer_id=%s
    """, (
        job.company_name,
        job.job_title,
        job.salary,
        job.location,
        job.contact_number,
        job.email,
        job.vacancies,
        job.experience_required,
        job.required_skills,
        job_id,
        job.employer_id
    ))
    updated_count = cursor.rowcount

    conn.commit()

    cursor.close()
    conn.close()

    if updated_count == 0:
        raise HTTPException(status_code=404, detail="Job not found for this employer")

    return {"message": "Job Updated Successfully"}

