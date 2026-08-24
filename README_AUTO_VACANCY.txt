SkillBridge - Automatic Vacancy Management

Employer final decisions now manage job vacancies automatically:

SELECTED
- Application is marked Selected.
- Vacancies decrease by exactly 1.
- If vacancies become 0, the job post is automatically removed.
- Other outstanding applications for that now-full job are removed.

NOT SELECTED / REJECTED
- Application is marked Not Selected.
- Vacancies are unchanged.

Safety
- The backend uses a database transaction and row locking.
- The same application cannot decrement a vacancy twice.
- A full vacancy cannot be selected again.

The existing jobseeker flow can continue to remove/finalize the displayed application after
the decision is shown.
