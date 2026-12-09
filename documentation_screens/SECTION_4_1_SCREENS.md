# 4.1 Screens / User Interface

This section presents the primary graphical user interfaces (UI) of **TalentSync**, demonstrating the candidate-facing portal, HR recruiter portal, and central Platform Administration governance suite. All screenshots have been captured directly from the live application environment.

---

## UI Screenshot Index

| Section No. | UI Screenshot Name | Viewport / Role | Primary Functional Features |
| :---: | :--- | :---: | :--- |
| **4.1.1** | **Landing Page** | Public / Guest | Hero value proposition, live platform metrics, navigation bar, and primary CTAs. |
| **4.1.2** | **Registration Page** | Public / Auth | Role selection toggle (Candidate vs HR Admin), input form validation, and OAuth SSO. |
| **4.1.3** | **Login Page** | Public / Auth | Secure credentials form, role selection, demo quick-access triggers, and password reset. |
| **4.1.4** | **Candidate Dashboard** | Candidate Portal | Live ATS score index, matched skills counter, live job recommendations, and skill gaps. |
| **4.1.5** | **Candidate Resume Upload** | Candidate Portal | Drag-and-drop resume upload zone, file integrity validator, and processed resume history. |
| **4.1.6** | **Candidate ATS Score** | Candidate Portal | Radial ATS gauge (85/100), keyword match breakdown, missing skills, and actionable advice. |
| **4.1.7** | **Candidate Settings Page** | Candidate Portal | Notification preference switches, privacy toggles, security credentials, and locale options. |
| **4.1.8** | **HR Admin Dashboard** | HR Recruiter Portal | Executive metric cards, live recruitment shortcuts, recent applications table, and skills donut. |
| **4.1.9** | **HR Admin Talent Pool** | HR Recruiter Portal | Global candidate registry, education/experience tags, ATS ranking scores, and resume viewer. |
| **4.1.10** | **HR Admin Analytics** | HR Recruiter Portal | Hiring velocity KPIs, ATS score distribution histogram, and applicant volume timeline. |
| **4.1.11** | **HR Admin Settings** | HR Recruiter Portal | Real-time applicant alert triggers, high-match candidate push rules, and system toggles. |
| **4.1.12** | **Platform Admin Dashboard** | Super Admin Portal | Global governance, cross-platform telemetry, system health summary, and dynamic KPI cards. |
| **4.1.13** | **Platform Admin System Audit Logs** | Super Admin Portal | Unified activity audit stream, multi-source event filtering, context inspector, and CSV export. |
| **4.1.14** | **Platform Admin Security & Access Logs** | Super Admin Portal | Real-time authentication tracking, success/failure ratios, IP origin distribution, and brute-force defenses. |
| **4.1.15** | **Platform Admin System Infrastructure & Health** | Super Admin Portal | 8-point live component probe grid (DB, NLP engine, Redis, Matcher, Storage), latency tracking, and diagnostics. |

---

### 4.1.1 Landing Page

![Figure 4.1.1: Landing Page](4.1.1_landing_page.png)

* **Figure 4.1.1:** TalentSync Public Landing Page.
* **Description:** The public entry page introduces TalentSync's AI-powered screening capabilities, featuring an intuitive hero section, live screening accuracy counters, real-time platform statistics, and seamless navigation to authentication portals.

---

### 4.1.2 Registration Page

![Figure 4.1.2: Registration Page](4.1.2_registration_page.png)

* **Figure 4.1.2:** Account Registration Interface.
* **Description:** Provides self-service onboarding for new users with role-segmented registration (Candidate or HR Recruiter), client-side input validation, password strength verification, and terms compliance.

---

### 4.1.3 Login Page

![Figure 4.1.3: Login Page](4.1.3_login_page.png)

* **Figure 4.1.3:** Secure Authentication Login Interface.
* **Description:** Provides credential-based access control with Argon2id hash verification, role-based routing (Candidate vs HR Admin), "Remember Me" session persistence, and automated lockout protection against brute-force attacks.

---

### 4.1.4 Candidate Dashboard

![Figure 4.1.4: Candidate Dashboard](4.1.4_candidate_dashboard.png)

* **Figure 4.1.4:** Candidate Personal Dashboard.
* **Description:** Displays the candidate's primary job search metrics including real-time ATS match score (85/100), detected skills count, live job recommendations tailored by TF-IDF matching, and high-priority skill gap alerts.

---

### 4.1.5 Candidate Resume Upload

![Figure 4.1.5: Candidate Resume Upload](4.1.5_candidate_resume_upload.png)

* **Figure 4.1.5:** Resume Upload and Document Processing Interface.
* **Description:** Enables drag-and-drop document uploading supporting PDF and DOCX formats (up to 5MB) with automated SHA-256 deduplication, real-time parsing status, and direct access to download or re-score stored resumes.

---

### 4.1.6 Candidate ATS Score

![Figure 4.1.6: Candidate ATS Score](4.1.6_candidate_ats_score.png)

* **Figure 4.1.6:** In-Depth ATS Resume Match Analysis.
* **Description:** Offers comprehensive resume diagnostics, including a radial visual gauge of the overall score (85/100), dimensional breakdown bars (keyword match, skills alignment, education fit), matched keywords with validation checkmarks, and actionable tips for missing industry keywords.

---

### 4.1.7 Candidate Settings Page

![Figure 4.1.7: Candidate Settings Page](4.1.7_candidate_settings_page.png)

* **Figure 4.1.7:** Candidate Profile & Notification Settings.
* **Description:** Allows candidates to configure communication preferences (Email, SMS alerts, AI match alerts), manage application visibility and privacy controls, and update password and account security settings.

---

### 4.1.8 HR Admin Dashboard

![Figure 4.1.8: HR Admin Dashboard](4.1.8_hr_admin_dashboard.png)

* **Figure 4.1.8:** HR Recruiter Executive Command Center.
* **Description:** Summarizes organizational hiring performance with KPI cards (Total Applicants, Resumes Analyzed, Shortlisted Count, Active Postings), fast-action workflow buttons, a recent applicant screening ledger, and an interactive skills demand donut chart.

---

### 4.1.9 HR Admin Talent Pool

![Figure 4.1.9: HR Admin Talent Pool](4.1.9_hr_admin_talent_pool.png)

* **Figure 4.1.9:** Global Talent Pool and Candidate Roster.
* **Description:** Houses the centralized talent repository across all active positions, featuring real-time fuzzy keyword search, degree and experience badges, parsed skills chips, ATS ranking scores, and one-click resume modal previewing and download actions.

---

### 4.1.10 HR Admin Analytics

![Figure 4.1.10: HR Admin Analytics](4.1.10_hr_admin_analytics.png)

* **Figure 4.1.10:** Hiring Intelligence and Talent Analytics.
* **Description:** Visualizes key recruiting telemetry including shortlisting conversion rates, average candidate screening velocity (2.4 hours), candidate ATS score distribution histograms, and multi-period application inflow trends over time.

---

### 4.1.11 HR Admin Settings

![Figure 4.1.11: HR Admin Settings](4.1.11_hr_admin_settings.png)

* **Figure 4.1.11:** System Configuration and HR Notification Engine.
* **Description:** Empowers recruitment administrators to configure instant alerts for incoming applications, threshold rules for automated candidate push notifications (>= 85% match), and AI scoring model configurations.

---

### 4.1.12 Platform Admin Dashboard

![Figure 4.1.12: Platform Admin Dashboard](4.1.12_platform_admin_dashboard.png)

* **Figure 4.1.12:** Central Platform Administration Dashboard & Governance.
* **Description:** Acts as the super-administrative command center, displaying cross-platform system telemetry: Total Users (2,222 across Candidates, HR, and Admins), Active Users (103), Total Jobs (109), Processed Resumes (417), Platform Avg ATS Score (9.8/100), and real-time Subsystem Health probes (Database, Storage, Auth, Parsers, ATS Engine).

---

### 4.1.13 Platform Admin System Audit Logs

![Figure 4.1.13: Platform Admin System Audit Logs](4.1.13_platform_admin_system_logs.png)

* **Figure 4.1.13:** Unified System Audit & Activity Stream.
* **Description:** Provides an immutable audit trail capturing mission-critical system operations (startup events, model reloads, admin logins, API job synchronizations, and security checks) with event severity tags, actor details, timestamps, context parameters, and CSV export functionality.

---

### 4.1.14 Platform Admin Security & Access Logs

![Figure 4.1.14: Platform Admin Security & Access Logs](4.1.14_platform_admin_security_logs.png)

* **Figure 4.1.14:** Security Fraud Detection and Authentication Access Logs.
* **Description:** Monitors authentication integrity across the platform, presenting real-time KPIs (Total Login Attempts, Success Rate 63.1%, Failed Attempts), top failed IP origins, targeted account breakdowns, and outlier detection for anti-gaming compliance.

---

### 4.1.15 Platform Admin System Infrastructure & Health

![Figure 4.1.15: Platform Admin System Infrastructure & Health](4.1.15_platform_admin_system_health.png)

* **Figure 4.1.15:** Subsystem Infrastructure Probes & Diagnostics.
* **Description:** Visualizes live health statuses and microsecond response latencies for all 8 core platform subsystems, including Adzuna Live Jobs, ATS & Skill Engine, Authentication & RBAC, SQLite/PostgreSQL Database, Email Delivery, Resume File Storage, Job Matching Engine, and Resume Parser Pipeline.
