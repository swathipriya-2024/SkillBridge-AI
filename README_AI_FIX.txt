SkillBridge AI Interview - Gemini SDK Fix

This version migrates from the deprecated google-generativeai package to Google's
current google-genai SDK.

Backend/.env:
GEMINI_API_KEY=YOUR_REAL_KEY
GEMINI_MODEL=gemini-3.6-flash

Then:
pip install -r requirements.txt
uvicorn main:app --reload

If Gemini itself rejects a request, the website now shows the actual sanitized
provider error instead of only 'temporarily unavailable'.


Latest update: Apply Now now opens a Take AI Interview confirmation, followed by language selection. The AI generates exactly 5 role-specific questions. After completion, the application is submitted and a professional success screen with a subtle sparkling effect is shown.
