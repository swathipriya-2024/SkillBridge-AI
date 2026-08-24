SkillBridge Complete Final Project - Latest Fix

This is the complete project folder.
Latest fix included:
- After the 5th AI interview question, a submitting screen appears immediately.
- The application is submitted automatically.
- On success, "Job Applied Successfully" is shown with the AI interview score.
- If the backend rejects optional AI fields, the frontend retries with the minimum application payload.
- On failure, the user sees a Try Again button instead of getting stuck.

Run backend from the Backend folder:
    cd Backend
    pip install -r requirements.txt
    python -m uvicorn main:app --reload

Open the project using the frontend as you were previously running it.
