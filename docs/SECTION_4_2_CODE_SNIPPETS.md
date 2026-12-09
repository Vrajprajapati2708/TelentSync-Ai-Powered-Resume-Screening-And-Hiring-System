# 4.2 Code Snippets (Core Logic Implementation)

This section documents the primary algorithmic, mathematical, and security implementations powering **TalentSync**. Each sub-section details the problem statement, mathematical formulations, and production-grade source code snippets.

---

## Code Snippet Index

| Section | Logic Module | File Path | Core Technology / Technique |
| :---: | :--- | :--- | :--- |
| **4.2.1** | **ATS Score Grading Engine** | `app/ml/ats/ats_checker.py` | Multi-dimensional 100-point rubric with role-isolated anti-leak protection. |
| **4.2.2** | **Hybrid NLP Skill Extractor** | `app/ml/skill_extraction/extract_skills.py` | spaCy NER pipeline with contextual section-boundary detection and regex fallback. |
| **4.2.3** | **Two-Stage Job Recommendation Engine** | `app/ml/recommendation/recommend_jobs.py` | Vectorized TF-IDF Cosine Similarity ($40\%$) + Jaccard Skill Overlap ($60\%$). |
| **4.2.4** | **Anti-Gaming Skill Velocity Engine (SAL)** | `app/ml/velocity/learning_timeline_engine.py` | Cognitive multi-skill acquisition time estimation and rapid ATS gaming detection. |
| **4.2.5** | **Isolation Forest Outlier Detection** | `app/ml/outlier/outlier_detector.py` | Unsupervised anomaly detection for keyword-stuffing and corrupt files. |
| **4.2.6** | **Authentication, Brute-Force Lockout & RBAC** | `app/controllers/auth_controller.py` & `app/utils/security.py` | Sliding-window attempt tracking, Argon2id hashing, and route decorators. |

---

### 4.2.1 Multi-Dimensional ATS Score Engine

* **File:** `app/ml/ats/ats_checker.py`
* **Purpose:** Evaluates applicant resumes against standard Applicant Tracking System (ATS) benchmarks across five distinct criteria totaling 100 points:
  1. **Technical Skills (40 pts):** Evaluates extracted competencies ($4\text{ pts/skill}$, max 40).
  2. **Contact Completeness (15 pts):** Validates email, phone, LinkedIn, and GitHub presences.
  3. **Education Alignment (15 pts):** Verifies degree levels, university citations, and GPA.
  4. **Work Experience (15 pts):** Scans for company tenure, titles, and project context.
  5. **Content Density (15 pts):** Assesses word count hygiene ($\ge 300\text{ words}$).
* **Anti-Gaming Defense:** When accessed by candidates (`is_hr=False`), coarse performance bands and hygiene recommendations are served. Exact keyword answer sheets are reserved exclusively for HR recruiters (`is_hr=True`).

```python
def compute_ats_score(text: str, job_skills: list[str] | None = None, is_hr: bool = False) -> dict:
    """
    Calculate 100-point ATS score for a parsed resume text.
    Implements anti-leaking guards to protect assessment integrity.
    """
    if not text:
        return _empty_ats(is_hr=is_hr)

    text_lower = text.lower()
    suggestions = []
    breakdown = {}

    # 1. Technical Skills Score (Max 40 pts: 4 pts per extracted skill)
    skills = extract_skills(text)
    skill_pts = min(len(skills) * 4, 40)
    breakdown['skills'] = skill_pts
    if skill_pts < 20:
        suggestions.append("Add more technical skills — aim for at least 10 relevant competencies.")

    # 2. Contact Information Completeness (Max 15 pts)
    contact_pts = sum(4 for pat in _CONTACT_PATTERNS if re.search(pat, text_lower))
    contact_pts = min(contact_pts, 15)
    breakdown['contact_info'] = contact_pts
    if contact_pts < 8:
        suggestions.append("Include your email, phone, LinkedIn, and GitHub profile URLs.")

    # 3. Education Section Presence (Max 15 pts)
    edu_pts = min(sum(3 for kw in _EDUCATION_WORDS if kw in text_lower), 15)
    breakdown['education'] = edu_pts
    if edu_pts < 9:
        suggestions.append("Add a structured Education section with degree, university, and CGPA.")

    # 4. Work Experience & Project History (Max 15 pts)
    exp_pts = min(sum(3 for kw in _EXPERIENCE_WORDS if kw in text_lower), 15)
    breakdown['experience'] = exp_pts
    if exp_pts < 9:
        suggestions.append("Detail an Experience / Internship section with role titles and responsibilities.")

    # 5. Content Density & Readability (Max 15 pts: 1 pt per 20 words)
    word_count = len(text.split())
    length_pts = min(int(word_count / 20), 15)
    breakdown['content_length'] = length_pts
    if word_count < 150:
        suggestions.append("Resume appears too brief — expand on project impact and quantifiable achievements.")

    # Final Aggregation (Bounded 0 to 100)
    total = max(min(sum(breakdown.values()), 100), 0)

    # Role-Based Diagnostics Isolation (Anti-Cheat Guard)
    if job_skills:
        cand_lower = {s.lower() for s in skills}
        job_lower = {s.lower() for s in job_skills}
        missing = [s for s in job_skills if s.lower() not in cand_lower]
        match_ratio = len(cand_lower & job_lower) / len(job_lower) if job_lower else 0

        if is_hr:
            # HR Recruiters inspect exact missing keyword diagnostics
            if missing:
                suggestions.append(f"Missing required job skills: {', '.join(missing[:5])}")
        else:
            # Candidates receive high-level conceptual guidance without leaking exact test keywords
            if match_ratio < 0.4:
                suggestions.append("Low domain alignment with target role. Demonstrate hands-on tool usage.")
            elif match_ratio < 0.75:
                suggestions.append("Moderate alignment. Detail practical implementations and measurable outcomes.")
            else:
                suggestions.append("Strong domain alignment. Highlight system architecture and leadership impact.")

    return {
        'score': total,
        'grade': _grade(total),
        'breakdown': breakdown,
        'suggestions': suggestions,
        'skills': skills,
    }
```

---

### 4.2.2 Context-Aware NLP Skill Extractor

* **File:** `app/ml/skill_extraction/extract_skills.py`
* **Purpose:** Identifies professional skill entities from unstructured document text.
* **Architecture:**
  - **Primary Engine:** A custom-trained spaCy Named Entity Recognition (NER) pipeline loaded into memory once at application boot for millisecond inferencing.
  - **Contextual Fallback Engine:** Employs regex section boundary parsing (`_SKILLS_SECTION_HEADERS`) to isolate dedicated skill blocks, eliminating false positives from prose sentences.

```python
# Regex boundary patterns identifying dedicated skills sections
_SKILLS_SECTION_HEADERS = re.compile(
    r'(?:^|\n)\s*(?:technical\s+)?skills?'
    r'(?:\s+(?:summary|set|profile|&\s+abilities|and\s+abilities|/\s*competencies))?'
    r'\s*[:\-]?\s*\n',
    re.IGNORECASE
)

_NEXT_SECTION_HEADER = re.compile(
    r'\n\s*(?:experience|education|projects?|work\s+history|employment|'
    r'certifications?|awards?|achievements?|languages?|interests?|'
    r'references?|hobbies?|publications?|summary|objective|profile)\s*[:\-]?\s*\n',
    re.IGNORECASE
)

def _extract_skills_section(text: str) -> str:
    """Isolate dedicated Skills section from resume text using regex lookaheads."""
    match = _SKILLS_SECTION_HEADERS.search(text)
    if not match:
        return ''
    start = match.end()
    end_match = _NEXT_SECTION_HEADER.search(text, start)
    end = end_match.start() if end_match else min(start + 800, len(text))
    return text[start:end]

def extract_skills(text: str) -> list[str]:
    """
    Two-stage hybrid skill extraction:
    1. spaCy Named Entity Recognizer (custom-trained on tech corpus).
    2. Context-aware section boundary scanner with frequency filtering.
    """
    if not text or not text.strip():
        return []

    # Primary Path: spaCy NER Pipeline
    if is_ner_available():
        try:
            doc = _nlp(text[:10000])  # Process up to 10k characters safely
            ner_skills = {ent.text.strip().title() for ent in doc.ents if ent.label_ == "SKILL"}
            if ner_skills:
                return sorted(ner_skills)
        except Exception as e:
            logger.warning(f"spaCy NER inference failed: {e}. Falling back to regex.")

    # Fallback Path: Section-Isolated Boundary Extraction
    skills_section = _extract_skills_section(text)
    if skills_section.strip():
        text_lower = skills_section.lower()
        found = {skill.title() for skill in ALL_SKILLS if re.search(r'\b' + re.escape(skill) + r'\b', text_lower)}
        return sorted(found)

    # Full-Text Fallback: Requires 2+ occurrences to reject incidental prose mentions
    text_lower = text.lower()
    found = set()
    for skill in ALL_SKILLS:
        matches = list(re.finditer(r'\b' + re.escape(skill) + r'\b', text_lower))
        if len(matches) >= 2:
            found.add(skill.title())

    return sorted(found)
```

---

### 4.2.3 Two-Stage Hybrid Job Recommendation Engine

* **File:** `app/ml/recommendation/recommend_jobs.py`
* **Purpose:** Ranks candidate compatibility against open vacancies by blending semantic similarity with hard skill verification.
* **Mathematical Formula:**
  $$\text{Final Match Score} = (0.40 \times \text{Cosine Similarity}_{\text{TF-IDF}}) + (0.60 \times \text{Skill Overlap Ratio})$$
  Where:
  $$\text{Cosine Similarity}(\vec{u}, \vec{v}) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\| \|\vec{v}\|}$$
  $$\text{Skill Overlap Ratio} = \frac{|S_{\text{candidate}} \cap S_{\text{job}}|}{|S_{\text{job}}|}$$

```python
SEMANTIC_WEIGHT = 0.40   # TF-IDF cosine similarity weight
SKILL_WEIGHT    = 0.60   # Direct skill overlap ratio weight

def recommend_jobs(candidate_skills: list[str],
                   jobs: list[dict],
                   top_n: int = 10,
                   candidate_resume_text: str | None = None,
                   for_hr: bool = False) -> list[dict]:
    """
    Ranks vacancies using two-stage vectorized matching:
      Stage 1 (Semantic): Fast TF-IDF matrix dot-product.
      Stage 2 (Syntactic): Exact set-theoretic skill intersection.
    """
    if not jobs:
        return []

    # 1. Text Normalization
    candidate_text = preprocess_to_string(candidate_resume_text or ' '.join(candidate_skills))
    job_texts = [
        preprocess_to_string(f"{j.get('title', '')} {j.get('skills', '')} {j.get('description', '')}")
        for j in jobs
    ]

    # 2. Vectorized TF-IDF Matrix Multiplication
    vectorizer = get_vectorizer()
    if vectorizer.is_sklearn:
        from sklearn.metrics.pairwise import cosine_similarity as sk_cos
        cand_vec = vectorizer.transform(candidate_text)
        job_matrix = vectorizer.transform_many(job_texts)
        sim_scores = sk_cos(cand_vec, job_matrix).flatten()
    else:
        all_vecs = vectorizer.fit_transform([candidate_text] + job_texts)
        sim_scores = [cosine_similarity(all_vecs[0], v) for v in all_vecs[1:]]

    # 3. Composite Score Calculation
    results = []
    for i, job in enumerate(jobs):
        job_skills = [s.strip() for s in job.get('skills', '').split(',') if s.strip()]
        overlap = skill_overlap_score(candidate_skills, job_skills)
        semantic = float(sim_scores[i]) if i < len(sim_scores) else 0.0

        # Weighted Hybrid Formulation
        final_score = (SEMANTIC_WEIGHT * semantic) + (SKILL_WEIGHT * overlap)
        match_pct = min(int(final_score * 100), 100)
        if match_pct <= 0:
            continue

        enriched = dict(job)
        enriched['match_percentage'] = match_pct
        enriched['score'] = round(final_score, 4)
        enriched['tfidf_score'] = round(semantic, 4)
        enriched['skill_score'] = round(overlap, 4)

        # Context-Aware Output Formatting
        cand_lower = {s.lower() for s in candidate_skills}
        if for_hr:
            enriched['matched_skills'] = [s for s in job_skills if s.lower() in cand_lower]
            enriched['missing_skills'] = [s for s in job_skills if s.lower() not in cand_lower]
        else:
            enriched['match_band'] = ('High Match' if match_pct >= 75 
                                      else 'Moderate Match' if match_pct >= 45 
                                      else 'Developing Match')

        results.append(enriched)

    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_n]
```

---

### 4.2.4 Anti-Gaming Skill Velocity & Learning Timeline Engine (SAL)

* **File:** `app/ml/velocity/learning_timeline_engine.py`
* **Purpose:** Prevents candidates from gaming ATS scores by adding complex technical competencies within unrealistic timeframes (e.g. adding Kubernetes, Distributed Systems, and PyTorch within 48 hours).
* **Mathematical Multitasking Learning Model:**
  $$T_{\text{required}} = \max(T_{\text{skills}}) + 0.5 \times \sum_{i=2}^{k} T_i$$
  $$\text{Velocity Ratio} = \frac{\Delta t_{\text{elapsed}}}{T_{\text{required}}}$$
  If $\Delta t_{\text{elapsed}} < \text{Threshold}$ and $T_{\text{required}} > \text{Capacity}$, an outlier anomaly flag is registered.

```python
# Canonical baseline calendar days required to acquire functional competency
CANONICAL_LEARNING_DAYS: dict[str, float] = {
    # Tier 1: Tools & Markup (3 - 7 days)
    'html': 5.0, 'css': 7.0, 'git': 7.0, 'postman': 5.0, 'markdown': 3.0,
    # Tier 2: Languages & Full-Stack Frameworks (21 - 45 days)
    'python': 30.0, 'javascript': 30.0, 'sql': 21.0, 'react': 30.0, 'django': 35.0, 'docker': 25.0,
    # Tier 3: Deep Systems, Cloud & AI Architecture (45 - 90 days)
    'kubernetes': 60.0, 'aws': 60.0, 'distributed systems': 75.0, 'machine learning': 75.0, 'deep learning': 90.0,
}

def compute_required_learning_time(skills: list[str]) -> float:
    """
    Computes realistic cognitive acquisition time for multiple newly claimed skills.
    Formula: max(T) + 0.5 * sum(remaining) to model cognitive multitasking limits.
    """
    if not skills:
        return 0.0

    times = [CANONICAL_LEARNING_DAYS.get(s.strip().lower(), 14.0) for s in skills if s.strip()]
    if not times:
        return 0.0

    times.sort(reverse=True)
    primary = times[0]
    secondary = sum(times[1:]) * 0.5
    return round(primary + secondary, 1)

def detect_velocity_anomaly(prev_skills: list[str], curr_skills: list[str], elapsed_days: float) -> dict:
    """
    Detects impossible skill acquisition velocities across successive uploads.
    Flags candidates attempting keyword injection attacks to inflate ATS rankings.
    """
    prev_set = {s.strip().lower() for s in prev_skills if s.strip()}
    added_skills = [s for s in curr_skills if s.strip().lower() not in prev_set]

    if not added_skills:
        return {'is_anomaly': False, 'severity': 'none', 'reason': 'No new skills added.'}

    required_days = compute_required_learning_time(added_skills)
    velocity_ratio = elapsed_days / required_days if required_days > 0 else 1.0

    # Flag condition: Less than 7 days elapsed but requires > 30 days of study
    is_anomaly = (elapsed_days < 7.0 and required_days >= 30.0) or (velocity_ratio < 0.15)
    severity = 'high' if velocity_ratio < 0.08 else 'medium' if is_anomaly else 'none'

    return {
        'is_anomaly': is_anomaly,
        'severity': severity,
        'added_skills': added_skills,
        'elapsed_days': round(elapsed_days, 2),
        'estimated_learning_days': required_days,
        'velocity_ratio': round(velocity_ratio, 3),
        'reason': f"Claimed {len(added_skills)} skills requiring ~{required_days}d in {elapsed_days:.1f}d."
    }
```

---

### 4.2.5 Statistical Outlier & Keyword-Stuffing Detection

* **File:** `app/ml/outlier/outlier_detector.py`
* **Purpose:** Unsupervised identification of anomalous resumes in the candidate pool using **IsolationForest** combined with hard heuristic bounds.
* **Heuristics:**
  - $\text{Score} \le 8$: Corrupt, unreadable, or spam resume upload.
  - $\text{Score} \ge 99$: Suspicious keyword stuffing (e.g. white-font hidden text exploits).

```python
from sklearn.ensemble import IsolationForest
import numpy as np

def detect_outliers(candidates: list[dict]) -> list[dict]:
    """
    Flags statistical anomalies and manipulation attempts across the applicant pool.
    Combines Isolation Forest unsupervised modeling with deterministic guardrails.
    """
    if not candidates:
        return candidates

    scores = [c.get('ats_score') or 0 for c in candidates]
    valid_indices = [i for i, s in enumerate(scores) if s > 0]
    is_outlier_ml = [False] * len(scores)

    # 1. Unsupervised Isolation Forest Modeling (Active for candidate cohorts >= 20)
    if len(valid_indices) >= 20:
        try:
            valid_scores = np.array([scores[i] for i in valid_indices]).reshape(-1, 1)
            # 2% contamination parameter for high-confidence outlier isolation
            model = IsolationForest(contamination=0.02, random_state=42)
            preds = model.fit_predict(valid_scores)
            for idx_in_valid, orig_idx in enumerate(valid_indices):
                if preds[idx_in_valid] == -1:
                    is_outlier_ml[orig_idx] = True
        except Exception:
            pass

    # 2. Deterministic Boundary Rules
    for i, candidate in enumerate(candidates):
        score = scores[i]
        db_outlier = candidate.get('is_outlier') == 1

        if score == 0:
            candidate['outlier_flag'] = False
            candidate['outlier_reason'] = ''
        elif 0 < score <= 8:
            candidate['outlier_flag'] = True
            candidate['outlier_reason'] = '⚠️ Corrupted, unreadable, or spam resume text (<8 score)'
        elif score >= 99:
            candidate['outlier_flag'] = True
            candidate['outlier_reason'] = '⚠️ Keyword stuffing detected: Extreme score (>98) suggests white-font exploit'
        elif db_outlier:
            candidate['outlier_flag'] = True
            candidate['outlier_reason'] = '⚠️ Learning velocity anomaly: Impossible skill progression speed'
        elif is_outlier_ml[i] and (score < 12 or score > 96):
            candidate['outlier_flag'] = True
            candidate['outlier_reason'] = '⚠️ Statistical outlier flagged by IsolationForest model'
        else:
            candidate['outlier_flag'] = False
            candidate['outlier_reason'] = ''

    return candidates
```

---

### 4.2.6 Security, Brute-Force Lockout & RBAC Route Guards

* **Files:** `app/controllers/auth_controller.py` & `app/utils/security.py`
* **Purpose:** Implements defense-in-depth security:
  1. **Sliding-Window Lockout:** Automatically halts automated brute-force attacks after 5 consecutive failures within a 15-minute window.
  2. **Role-Based Access Control (RBAC):** Decorator-driven route protection enforcing least-privilege principles across Candidate, HR, and Admin domains.

```python
# --- Account Lockout Logic (app/controllers/auth_controller.py) ---
LOCKOUT_THRESHOLD = 5
LOCKOUT_WINDOW_MINUTES = 15

def check_account_lockout(email: str) -> tuple[bool, str]:
    """
    Inspects login attempt audit history within a rolling 15-minute sliding window.
    Enforces automated lockout if 5 consecutive failed authentications occur.
    """
    if not email:
        return False, ""

    window_start = (datetime.now() - timedelta(minutes=LOCKOUT_WINDOW_MINUTES)).strftime('%Y-%m-%d %H:%M:%S')

    with get_db() as conn:
        attempts = conn.execute(
            """SELECT success FROM login_attempts 
               WHERE email=? AND attempted_at >= ? 
               ORDER BY id DESC LIMIT ?""",
            (email.strip().lower(), window_start, LOCKOUT_THRESHOLD)
        ).fetchall()

    if len(attempts) >= LOCKOUT_THRESHOLD and all(r['success'] == 0 for r in attempts):
        logger.warning(f"Brute-force lockout triggered for: {email}")
        return True, f"Account temporarily locked for {LOCKOUT_WINDOW_MINUTES} minutes due to excessive failed attempts."

    return False, ""


# --- RBAC Route Decorators (app/utils/security.py) ---
def login_required(f):
    """Enforces active cryptographic session existence."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            return jsonify({'success': False, 'message': 'Authentication required. Please log in.'}), 401
        return f(*args, **kwargs)
    return decorated

def role_required(*allowed_roles):
    """
    Enforces Role-Based Access Control (RBAC) permissions.
    Verifies current user identity against authorized roles and active account status.
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user_id = session.get('user_id')
            if not user_id:
                return jsonify({'success': False, 'message': 'Authentication required.'}), 401

            with get_db() as conn:
                user = conn.execute("SELECT role, is_verified FROM users WHERE id=?", (user_id,)).fetchone()

            if not user or user['role'] not in allowed_roles:
                return jsonify({'success': False, 'message': 'Access denied: Insufficient privileges.'}), 403

            if not user['is_verified']:
                session.clear()
                return jsonify({'success': False, 'message': 'Account is deactivated. Access revoked.'}), 403

            return f(*args, **kwargs)
        return decorated
    return decorator
```

