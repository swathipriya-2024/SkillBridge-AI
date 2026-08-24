SKILLBRIDGE FEEDBACK + APPLICATION DECISION FIX

1. Employer Select / Not Select no longer deletes the application immediately.
2. The application status is saved as Selected or Not Selected.
3. Job seeker sees a formal decision message on the Applied Jobs section.
4. Clicking OK removes that application from the job-seeker page and then opens
   the feedback form.
5. Feedback supports 1-5 stars, emoji selection, and an optional written comment.
6. Feedback is stored in the MySQL `feedback` table through POST /feedback.
7. The home page index.html loads saved feedback from GET /feedback when the
   user clicks "View Feedbacks".
8. When a final vacancy is filled, the job post is still deleted automatically,
   but application rows are retained until the applicants acknowledge their
   decisions, so they can still see the message.
9. Application rows now store job/company snapshots so decisions remain visible
   even after the job post is deleted.

IMPORTANT:
Restart the FastAPI backend after replacing the project files so the startup
database migration adds the new snapshot columns.
