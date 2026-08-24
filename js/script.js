const API_URL = "http://127.0.0.1:8000";

function getCurrentUser() {
    const savedUser = localStorage.getItem("user");
    return savedUser ? JSON.parse(savedUser) : null;
}


// ======================
// PROFILE MENU
// ======================

function toggleProfileMenu() {
    const dropdown = document.getElementById("profileDropdown");
    if (dropdown) dropdown.classList.toggle("open");
}

document.addEventListener("click", function (event) {
    const menu = document.getElementById("profileMenu");
    const dropdown = document.getElementById("profileDropdown");
    if (menu && dropdown && !menu.contains(event.target)) {
        dropdown.classList.remove("open");
    }
});

function populateProfileMenu() {
    const user = getCurrentUser();
    if (!user) return;

    const name = user.full_name || "User";
    const email = user.email || "";

    const nameEl = document.getElementById("profileName");
    const emailEl = document.getElementById("profileEmail");
    const initialEl = document.getElementById("profileIconBtn");

    if (nameEl) nameEl.textContent = name;
    if (emailEl) emailEl.textContent = email;
    if (initialEl) initialEl.textContent = name.trim().charAt(0).toUpperCase() || "U";
}

document.addEventListener("DOMContentLoaded", populateProfileMenu);


// ======================
// LOGOUT
// ======================

function logout() {
    localStorage.removeItem("user");
    window.location.href = "login.html";
}


// ======================
// FORGOT / RESET PASSWORD
// ======================

function openForgotPassword() {
    const modal = document.getElementById("forgotPasswordModal");
    if (modal) modal.classList.add("is-open");
}

function closeForgotPassword() {
    const modal = document.getElementById("forgotPasswordModal");
    if (modal) modal.classList.remove("is-open");

    ["resetEmail", "resetNewPassword", "resetConfirmPassword"]
        .forEach(id => {
            const field = document.getElementById(id);
            if (field) field.value = "";
        });
}

async function resetPassword() {

    const email = document.getElementById("resetEmail").value.trim();
    const newPassword = document.getElementById("resetNewPassword").value;
    const confirmPassword = document.getElementById("resetConfirmPassword").value;

    if (!email || !newPassword || !confirmPassword) {
        alert("Please fill in every field.");
        return;
    }

    if (newPassword !== confirmPassword) {
        alert("New password and confirm password do not match.");
        return;
    }

    try {
        const response = await fetch(`${API_URL}/reset-password`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email,
                new_password: newPassword
            })
        });

        const data = await response.json();

        if (response.status === 404 && data.detail === "Not Found") {
            alert(
                "The server couldn't find this feature (404 Not Found).\n\n" +
                "This usually means the backend needs to be restarted so it " +
                "picks up the latest main.py. Please restart the backend " +
                "server and try again."
            );
            return;
        }

        alert(data.message || data.detail || "Unable to reset password.");

        if (response.ok) {
            closeForgotPassword();
        }
    }
    catch (error) {
        console.log(error);
        alert("Unable to reach the server. Please try again.");
    }
}


// ======================
// REGISTER
// ======================

async function register() {

    const full_name = document.getElementById("full_name").value;
    const email = document.getElementById("email").value;
    const phone = document.getElementById("phone").value;
    const password = document.getElementById("password").value;
    const role = document.getElementById("role").value;

    const response = await fetch(`${API_URL}/register`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            full_name,
            email,
            phone,
            password,
            role
        })
    });

    const data = await response.json();

    alert(data.message);

    if(data.message.includes("Registered")){
        window.location.href = "login.html";
    }
}


// ======================
// LOGIN
// ======================

async function login() {

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    const response = await fetch(`${API_URL}/login`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            email,
            password
        })
    });

    const data = await response.json();

    alert(data.message);

    if(data.message === "Login Successful"){

        localStorage.setItem(
            "user",
            JSON.stringify(data.user)
        );

        window.location.href = "dashboard.html";
    }
}


// ======================
// POST JOB
// ======================

async function addJob() {

    const employer = getCurrentUser();
    if (!employer || employer.role !== "employer") {
        alert("Please log in as an employer to post a vacancy.");
        return;
    }

    const company_name =
        document.getElementById("company_name").value;

    const job_title =
        document.getElementById("job_title").value;

    const salary =
        document.getElementById("salary").value;

    const location =
        document.getElementById("location").value;

    const contact_number =
        document.getElementById("contact_number").value;

    const email =
        document.getElementById("job_email").value;

    const vacancies =
        document.getElementById("vacancies").value;

    const experience_required =
        document.getElementById("experience_required").value;

    const required_skills =
        document.getElementById("required_skills").value;

    const response = await fetch(`${API_URL}/add-job`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            employer_id: employer.user_id,
            company_name,
            job_title,
            salary,
            location,
            contact_number,
            email,
            vacancies,
            experience_required,
            required_skills
        })
    });

    const data = await response.json();

    alert(data.message);

    if(data.message === "Job Added Successfully"){
        loadJobs();
    }
}

// ======================
// LOAD JOBS
// ======================

async function loadJobs() {

    const jobsContainer =
        document.getElementById("jobsContainer");

    if (!jobsContainer) return;

    let userSkills = "";
    const skillsInput = document.getElementById("skills");

    if (skillsInput) {
        userSkills = skillsInput.value.toLowerCase();
    }

    let userLocation = "";
    const locationInput =
        document.getElementById("location");

    if (locationInput) {
        userLocation =
            locationInput.value.toLowerCase().trim();
    }

    const currentUser = getCurrentUser();
    const jobsUrl = currentUser && currentUser.role === "employer"
        ? `${API_URL}/employer/${currentUser.user_id}/jobs`
        : `${API_URL}/jobs`;

    const response = await fetch(jobsUrl, { cache: "no-store" });

    if (!response.ok) {
        jobsContainer.innerHTML = "<p>Unable to refresh vacancies. Please reload the page.</p>";
        return;
    }

    const jobs = await response.json();

    jobsContainer.innerHTML = "";

    if (!Array.isArray(jobs) || jobs.length === 0) {
        jobsContainer.innerHTML = "<p>No active vacancies posted.</p>";
        return;
    }

    jobs.forEach(job => {

        let match = 0;
        let locationScore = 0;
        let missingSkills = [];
        let suggestion = "";

        // Location Match
        if (
            userLocation &&
            job.location &&
            job.location.toLowerCase().trim() === userLocation
        ) {
            locationScore = 50;
        }

        let skillScore = 0;

        if (job.required_skills) {

            const jobSkills =
                job.required_skills
                .toLowerCase()
                .split(",")
                .map(skill => skill.trim());

            const userSkillList =
                userSkills
                .toLowerCase()
                .split(",")
                .map(skill => skill.trim());

            let matchedSkills = 0;

            jobSkills.forEach(skill => {

                if (userSkillList.includes(skill)) {
                    matchedSkills++;
                }
                else {
                    missingSkills.push(skill);
                }

            });

            skillScore = Math.round(
                (matchedSkills / jobSkills.length) * 50
            );
        }

        match = Math.min(locationScore + skillScore, 100);

        if (missingSkills.length > 0) {
            suggestion =
                "Learn: " + missingSkills.join(", ");
        }

        jobsContainer.innerHTML += `
        <div class="job-card">

            <h3>${job.job_title}</h3>

            <p><b>Company:</b> ${job.company_name}</p>

            <p><b>Salary:</b> ₹${job.salary}</p>

            <p><b>Location:</b> ${job.location}</p>

            <p><b>Vacancies:</b> ${job.vacancies}</p>

            <p><b>Experience:</b>
            ${job.experience_required}</p>

            <p><b>Skills:</b>
            ${job.required_skills}</p>

        
            <div class="actions">
                <button class="edit"
                    onclick="editJob(${job.job_id})">
                    ✏️ Edit
                </button>

                <button class="delete"
                    onclick="deleteJob(${job.job_id})">
                    🗑️ Delete
                </button>
            </div>

        </div>
        `;
    });
}

// ======================
// APPLY JOB
// ======================

async function applyJob(job_id) {

    const user =
        JSON.parse(localStorage.getItem("user"));

    if(!user){
        alert("Please Login First");
        return;
    }

    const response =
        await fetch(`${API_URL}/apply-job`, {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            user_id: user.user_id,
            job_id: job_id
        })

    });

    const data =
        await response.json();

    alert(data.message);
}

async function deleteJob(job_id) {

    const employer = getCurrentUser();
    if (!employer || employer.role !== "employer") {
        alert("Only the employer who posted this job can delete it.");
        return;
    }

    if (!confirm("Delete this job?")) {
        return;
    }

    const response = await fetch(
        `${API_URL}/delete-job/${job_id}?employer_id=${employer.user_id}`,
        {
            method: "DELETE"
        }
    );

    const data = await response.json();
    alert(data.message);

    loadJobs();
}

async function editJob(job_id) {

    const employer = getCurrentUser();
    if (!employer || employer.role !== "employer") {
        alert("Only the employer who posted this job can edit it.");
        return;
    }

    const response = await fetch(
        `${API_URL}/employer/${employer.user_id}/jobs`
    );
    const jobs = await response.json();

    const job = jobs.find(j => j.job_id === job_id);

    if (!job) {
        alert("Job not found");
        return;
    }

    document.getElementById("company_name").value = job.company_name;
    document.getElementById("job_title").value = job.job_title;
    document.getElementById("salary").value = job.salary;
    document.getElementById("location").value = job.location;
    document.getElementById("contact_number").value = job.contact_number;
    document.getElementById("job_email").value = job.email;
    document.getElementById("vacancies").value = job.vacancies;
    document.getElementById("experience_required").value = job.experience_required;
    document.getElementById("required_skills").value = job.required_skills;

    document.getElementById("editJobId").value = job_id;

    document.getElementById("postJobButton").textContent = "Update Vacancy";

    document.getElementById("postJobButton").onclick = updateJob;

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}

async function updateJob() {

    const employer = getCurrentUser();
    if (!employer || employer.role !== "employer") {
        alert("Please log in as an employer to update a vacancy.");
        return;
    }

    const job_id = document.getElementById("editJobId").value;

    const company_name =
        document.getElementById("company_name").value;

    const job_title =
        document.getElementById("job_title").value;

    const salary =
        document.getElementById("salary").value;

    const location =
        document.getElementById("location").value;

    const contact_number =
        document.getElementById("contact_number").value;

    const email =
        document.getElementById("job_email").value;

    const vacancies =
        document.getElementById("vacancies").value;

    const experience_required =
        document.getElementById("experience_required").value;

    const required_skills =
        document.getElementById("required_skills").value;

    const response = await fetch(
        `${API_URL}/update-job/${job_id}`,
        {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                employer_id: employer.user_id,
                company_name,
                job_title,
                salary: Number(salary),
                location,
                contact_number,
                email,
                vacancies: Number(vacancies),
                experience_required,
                required_skills
            })
        }
    );

    const data = await response.json();

    alert(data.message);

    if (response.ok) {

        document.getElementById("postJobButton").textContent =
            "Post Vacancy";

        document.getElementById("postJobButton").onclick =
            addJob;

        document.getElementById("editJobId").value = "";

        loadJobs();
    }
}

// ======================
// AUTO LOAD JOBS
// ======================

async function loadApplications() {

    const employer = getCurrentUser();
    const container = document.getElementById("applicationsContainer");

    if (!container) return;

    if (!employer || employer.role !== "employer") {
        container.innerHTML = "";
        return;
    }

    const response = await fetch(
        `${API_URL}/employer/${employer.user_id}/applications`
    );

    const applications =
        await response.json();

    container.innerHTML = "";

    applications.forEach(app => {

       const status = app.status || "Pending";

       const dobDisplay = app.date_of_birth
            ? String(app.date_of_birth).slice(0, 10)
            : "Not provided";

       const photoHtml = app.photo
            ? `<img class="candidate-photo" src="${app.photo}" alt="${app.full_name}">`
            : `<div class="candidate-photo-placeholder">${(app.full_name || "?").trim().charAt(0).toUpperCase()}</div>`;

       container.innerHTML += `
<div class="job-card">

    <div class="candidate-header">
        ${photoHtml}
        <div>
            <h3>${app.full_name}</h3>
            <p class="candidate-dob"><b>Date of Birth:</b> ${dobDisplay}</p>
        </div>
    </div>

    <p><b>Email:</b> ${app.email}</p>

    <p><b>Phone:</b> ${app.phone}</p>

    <p><b>Qualification:</b> ${app.qualification || "Not provided"}</p>
    ${app.resume_url ? `<p><b>Resume:</b> <a href="${app.resume_url}" target="_blank" rel="noopener">View Resume</a></p>` : ""}
    ${app.linkedin_url ? `<p><b>LinkedIn:</b> <a href="${app.linkedin_url}" target="_blank" rel="noopener">View Profile</a></p>` : ""}
    ${app.github_url ? `<p><b>GitHub:</b> <a href="${app.github_url}" target="_blank" rel="noopener">View Profile</a></p>` : ""}

    <p><b>Applied For:</b> ${app.job_title}</p>

    <p><b>Company:</b> ${app.company_name}</p>

    <p><b>Status:</b> ${status}</p>
    <p><b>🤖 AI Interview Score:</b> ${app.interview_score ?? 'Not taken'}/100</p>
    <p><b>Language:</b> ${app.interview_language || '—'}</p>

    <div class="application-actions">
        <button class="select-candidate"
            onclick="updateApplicationStatus(${app.application_id}, 'Selected')">
            Select
        </button>
        <button class="not-select-candidate"
            onclick="updateApplicationStatus(${app.application_id}, 'Not Selected')">
            Not Select
        </button>
    </div>

</div>
`;

    });

}

async function updateApplicationStatus(applicationId, status) {
    const employer = getCurrentUser();
    if (!employer || employer.role !== "employer") {
        alert("Only the employer can update an application status.");
        return;
    }

    const response = await fetch(
        `${API_URL}/employer/applications/${applicationId}/status`,
        {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                employer_id: employer.user_id,
                status
            })
        }
    );

    const data = await response.json();
    alert(data.message || data.detail || "Unable to update application status.");

    if (response.ok) {
        // Refresh both sections. Previously only Applications Received was
        // refreshed, so My Posted Vacancies could continue showing an old
        // number even though the database had already changed.
        await Promise.all([
            loadApplications(),
            loadJobs()
        ]);
    }
}
function sendMessage(){
    alert("Button Working");
}

window.onload = function(){

    loadJobs();
    loadApplications();

};
