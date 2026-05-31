"""
extractor.py — CV profile extractor
Versi baru: skill detection dinamis berdasarkan JD (bukan hardcoded alias).
"""
import re
from datetime import datetime


def extract_skills_dynamic(cv_text: str, jd_skills: list) -> list:
    """
    Match skills dari CV berdasarkan skill list yang diekstrak dari JD.
    Menggunakan fuzzy alias matching (case-insensitive + variasi umum).
    """
    cv_lower = cv_text.lower()
    found_skills = set()

    for skill in jd_skills:
        skill_lower = skill.lower()

        # Buat variasi alias otomatis
        aliases = _generate_aliases(skill_lower)

        for alias in aliases:
            if alias in cv_lower:
                found_skills.add(skill)
                break

    return sorted(list(found_skills))


def _generate_aliases(skill: str) -> list:
    """Generate common aliases for a skill name."""
    aliases = [skill]

    # Remove spaces / add spaces
    aliases.append(skill.replace(" ", ""))
    aliases.append(skill.replace("-", " "))
    aliases.append(skill.replace(".", ""))

    # Common expansions
    expansions = {
        "autocad": ["auto cad", "autodesk autocad"],
        "sketchup": ["sketch up", "3d sketchup"],
        "revit": ["revit architecture", "autodesk revit"],
        "photoshop": ["adobe photoshop", "ps"],
        "illustrator": ["adobe illustrator", "ai"],
        "indesign": ["adobe indesign", "id"],
        "v-ray": ["vray", "v ray"],
        "d5 render": ["d5render", "d5"],
        "power bi": ["powerbi", "microsoft power bi"],
        "3d modeling": ["3d modelling", "3d visualization", "3d visualisation", "2d & 3d modeling"],
        "technical drawing": ["technical drawings", "drafting", "architectural drafting", "drafting & technical drawing"],
        "project management": ["project manager", "pm"],
        "machine learning": ["ml", "machinelearning"],
        "deep learning": ["dl", "deeplearning"],
        "javascript": ["js", "java script"],
        "node.js": ["nodejs", "node js"],
        "react": ["reactjs", "react.js"],
        "kubernetes": ["k8s"],
        "google analytics": ["ga", "google analytics 4", "ga4"],
        "microsoft office": ["ms office", "ms. office", "office suite"],
        "tensorflow": ["tf", "tensor flow"],
        "pytorch": ["torch", "py torch"],
    }

    if skill in expansions:
        aliases.extend(expansions[skill])

    # Remove duplicates while preserving order
    seen = set()
    result = []
    for a in aliases:
        if a not in seen and a:
            seen.add(a)
            result.append(a)

    return result


def score_job_title_dynamic(cv_text: str, jd_job_titles: list, role_summary: str = "") -> float:
    """
    Score job title relevance secara dinamis berdasarkan job titles dari JD.
    """
    cv_lower = cv_text.lower()

    if not jd_job_titles and not role_summary:
        return 0.5  # Neutral jika tidak ada referensi

    # Cek apakah ada title match dari JD
    for title in jd_job_titles:
        if title.lower() in cv_lower:
            return 1.0

    # Partial match (kata kunci dari title)
    all_title_words = set()
    for title in jd_job_titles:
        words = [w for w in title.lower().split() if len(w) > 3]
        all_title_words.update(words)

    if all_title_words:
        matched = sum(1 for w in all_title_words if w in cv_lower)
        ratio = matched / len(all_title_words)
        if ratio >= 0.6:
            return 0.8
        elif ratio >= 0.3:
            return 0.6

    # Fallback: summary keyword match
    if role_summary:
        summary_words = [w for w in role_summary.lower().split() if len(w) > 4]
        if summary_words:
            matched = sum(1 for w in summary_words if w in cv_lower)
            ratio = matched / len(summary_words)
            return max(0.3, min(0.7, ratio))

    return 0.3


def extract_candidate_profile(cv_text: str, jd_skills: list = None, jd_job_titles: list = None, role_summary: str = "") -> dict:
    """
    Main function: ekstrak profil kandidat dari teks CV.
    
    jd_skills: list skill dari JD (untuk dynamic skill matching)
    jd_job_titles: list job titles dari JD (untuk dynamic title scoring)
    """
    cv_lower = cv_text.lower()

    degree = "Unknown"
    major = "Unknown"
    university = "Unknown"
    gpa = None
    graduation_year = None

    # =====================================
    # NAME EXTRACTION
    # =====================================

    lines = [
        line.strip()
        for line in cv_text.split("\n")
        if line.strip()
    ]

    ignore_words = [
        "dibuat dengan profil jobstreet",
        "curriculum vitae",
        "resume",
        "drafter",
        "architect",
        "visualization",
        "designer",
        "profile",
        "profil",
        "engineer",
        "manager",
        "consultant",
        "specialist",
        "analyst",
        "developer",
    ]

    name = "Unknown"

    for line in lines[:15]:
        lower = line.lower()
        if any(word in lower for word in ignore_words):
            continue
        if "@" in line or "+" in line:
            continue
        if any(c.isdigit() for c in line):
            continue
        if line.isupper() and len(line) > 20:
            continue
        cleaned = line.strip("•-–| \t")
        if 2 <= len(cleaned.split()) <= 5 and len(cleaned) < 50:
            name = cleaned
            break
        if len(cleaned.split()) == 1 and len(cleaned) >= 3 and cleaned.isalpha():
            name = cleaned.title()
            break

    # =====================================
    # SKILL EXTRACTION — DINAMIS
    # =====================================

    if jd_skills:
        skills = extract_skills_dynamic(cv_text, jd_skills)
    else:
        # Fallback: ekstrak skill umum tanpa referensi JD
        skills = _extract_skills_fallback(cv_lower)

    # =====================================
    # CV FORMATTING SCORE
    # =====================================

    formatting_score = 0.0

    section_headers = [
        "experience", "education", "skills", "profile",
        "work experience", "professional experience",
        "riwayat", "pendidikan", "keahlian",
        "achievement", "award", "summary", "about me",
    ]
    header_count = sum(1 for h in section_headers if h in cv_lower)
    if header_count >= 5:
        formatting_score += 0.30
    elif header_count >= 3:
        formatting_score += 0.20
    elif header_count >= 1:
        formatting_score += 0.10

    has_email = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", cv_text))
    has_phone = bool(re.search(r"(\+62|08|\+1|\+44|\+61)\d{7,}", cv_text))
    if has_email:
        formatting_score += 0.15
    if has_phone:
        formatting_score += 0.10

    date_patterns = re.findall(
        r"(20\d{2})\s*[-–]\s*(20\d{2}|present|current|saat ini|now)",
        cv_lower,
    )
    if len(date_patterns) >= 3:
        formatting_score += 0.20
    elif len(date_patterns) >= 1:
        formatting_score += 0.10

    word_count = len(cv_text.split())
    if 200 <= word_count <= 1000:
        formatting_score += 0.15
    elif 100 <= word_count < 200 or 1000 < word_count <= 1500:
        formatting_score += 0.08

    bullet_count = cv_text.count("•") + cv_text.count("-") + cv_text.count("*")
    if bullet_count >= 10:
        formatting_score += 0.10
    elif bullet_count >= 5:
        formatting_score += 0.05

    formatting_score = min(formatting_score, 1.0)

    # =====================================
    # EXPERIENCE EXTRACTION
    # =====================================

    def month_index(year, month):
        return year * 12 + month

    def merge_periods(periods):
        if not periods:
            return []
        periods.sort(key=lambda x: x[0])
        merged = [periods[0]]
        for start, end in periods[1:]:
            last_start, last_end = merged[-1]
            if start <= last_end:
                merged[-1] = (last_start, max(last_end, end))
            else:
                merged.append((start, end))
        return merged

    current_year = 2024
    current_month = 8
    snapshot_index = month_index(current_year, current_month)

    month_map = {
        "jan": 1, "january": 1, "januari": 1,
        "feb": 2, "february": 2, "februari": 2,
        "mar": 3, "march": 3, "maret": 3,
        "apr": 4, "april": 4,
        "may": 5, "mei": 5,
        "jun": 6, "june": 6, "juni": 6,
        "jul": 7, "july": 7, "juli": 7,
        "aug": 8, "august": 8, "agustus": 8,
        "sep": 9, "sept": 9, "september": 9,
        "oct": 10, "okt": 10, "october": 10, "oktober": 10,
        "nov": 11, "november": 11,
        "dec": 12, "des": 12, "december": 12, "desember": 12,
    }

    periods = []
    experience_mode = False

    experience_sections = [
        "work experience", "work experiences",
        "professional experience", "professional experiences",
        "riwayat karier", "riwayat karir", "pengalaman kerja",
        "experiences", "experience", "w o r k e x p e r i e n c e",
    ]

    education_sections = [
        "education level", "formal education",
        "education", "educations", "pendidikan", "e d u c a t i o n",
    ]

    stop_sections = [
        "organizational experience", "organisational experience",
        "organization", "organisational", "organizational",
        "award", "awards", "achievement", "achievements",
        "committee", "competition", "volunteer",
        "non-formal education", "additional information",
        "soft and hard skills", "soft skills", "hard skills",
        "skills", "keahlian", "bahasa", "language", "languages",
        "a c h i e v e m e n t s", "s o f t a n d h a r d s k i l l s",
        "about me", "profile", "profil", "summary", "ringkasan",
    ]

    education_context_words = [
        "education", "formal education", "education level",
        "bachelor", "master", "b.arch", "m.arch",
        "sarjana", "magister", "student",
        "university", "universitas", "institute", "institut",
        "school", "vocational school", "smk", "sma",
        "college", "academy", "high school",
    ]

    for i, line in enumerate(lines):
        lower_line = line.lower().strip()

        if any(kw in lower_line for kw in stop_sections):
            experience_mode = False
            continue

        if any(section in lower_line for section in education_sections):
            experience_mode = False
            continue

        if any(section in lower_line for section in experience_sections):
            experience_mode = True
            continue

        if not experience_mode:
            continue

        context = " ".join(
            lines[max(0, i - 3): min(len(lines), i + 4)]
        ).lower()

        match = re.search(
            r"\(?([a-z]+)\s+(20\d{2})\s*[-–]\s*([a-z]+)\s+(20\d{2})\)?",
            lower_line,
        )
        if match:
            if any(w in context for w in education_context_words):
                continue
            s_m = month_map.get(match.group(1), 1)
            s_y = int(match.group(2))
            e_m = month_map.get(match.group(3), 12)
            e_y = int(match.group(4))
            periods.append((month_index(s_y, s_m), month_index(e_y, e_m)))
            continue

        match = re.search(
            r"\(?([a-z]+)\s+(20\d{2})\s*[-–]\s*(present|current|saat ini|now)\)?",
            lower_line,
        )
        if match:
            if any(w in context for w in education_context_words):
                continue
            s_m = month_map.get(match.group(1), 1)
            s_y = int(match.group(2))
            periods.append((
                month_index(s_y, s_m),
                month_index(current_year, current_month),
            ))
            continue

        match = re.search(
            r"(20\d{2})\s*[-–]\s*(present|current|saat ini|now)",
            lower_line,
        )
        if match:
            if any(w in context for w in education_context_words):
                continue
            s_y = int(match.group(1))
            periods.append((
                month_index(s_y, 1),
                month_index(current_year, current_month),
            ))
            continue

        match = re.search(r"(20\d{2})\s*[-–]\s*(20\d{2})", lower_line)
        if match:
            if any(w in context for w in education_context_words):
                continue
            s_y = int(match.group(1))
            e_y = int(match.group(2))
            periods.append((month_index(s_y, 1), month_index(e_y, 12)))
            continue

        if "saat ini" in lower_line:
            match = re.search(r"([a-z]+)\s+(20\d{2})", lower_line)
            if match:
                if any(w in context for w in education_context_words):
                    continue
                s_m = month_map.get(match.group(1), 1)
                s_y = int(match.group(2))
                periods.append((
                    month_index(s_y, s_m),
                    month_index(current_year, current_month),
                ))
                continue

    merged_periods = merge_periods(periods)
    total_months = sum(e - s for s, e in merged_periods)
    experience_years = total_months // 12
    experience_months = total_months % 12
    years_experience = round(total_months / 12, 1)
    experience_display = f"{experience_years} Tahun {experience_months} Bulan"

    # =====================================
    # GRADUATION STATUS
    # =====================================

    ongoing_markers = ["present", "current", "saat ini", "now", "ongoing", "berlangsung"]
    expected_markers = ["expected", "perkiraan", "diperkirakan", "anticipated"]

    edu_lines = []
    in_edu = False
    edu_stop_kw = [
        "work experience", "professional experience",
        "pengalaman kerja", "riwayat karir", "riwayat karier",
        "skills", "keahlian", "soft", "hard",
        "achievement", "award", "organization",
        "about me", "summary", "ringkasan",
        "non-formal education",
    ]

    for line in lines:
        ll = line.lower().strip()
        if any(s in ll for s in [
            "education level", "formal education",
            "education", "pendidikan",
            "e d u c a t i o n",
        ]):
            in_edu = True
            continue
        if in_edu and any(s in ll for s in edu_stop_kw):
            in_edu = False
        if in_edu:
            edu_lines.append(ll)

    def line_end_index_strict(line):
        w = line.lower()
        for marker in ongoing_markers:
            if marker in w:
                return snapshot_index
        for marker in expected_markers:
            if marker in w:
                rest = w[w.find(marker):]
                m = re.search(r"([a-z]+)?\s*(20\d{2})", rest)
                if m:
                    mon_str = (m.group(1) or "").strip()
                    yr = int(m.group(2))
                    mon = month_map.get(mon_str, 12)
                    return month_index(yr, mon)
                return snapshot_index
        m = re.search(r"[a-z]+\s+20\d{2}\s*[-–]\s*([a-z]+)\s+(20\d{2})", w)
        if m:
            return month_index(int(m.group(2)), month_map.get(m.group(1), 12))
        m = re.search(r"20\d{2}\s*[-–]\s*(20\d{2})", w)
        if m:
            return month_index(int(m.group(1)), 12)
        m = re.search(r"(20\d{2})", w)
        if m:
            return month_index(int(m.group(1)), 12)
        return None

    def find_end_for_entry(edu_lines, idx_e):
        for j in range(idx_e, min(len(edu_lines), idx_e + 4)):
            ei = line_end_index_strict(edu_lines[j])
            if ei is not None:
                return ei
        return None

    master_kw_list = ["master of architecture", "master of", "magister", "s2", "m.arch", "master's degree", "master degree"]
    bachelor_kw_list = ["bachelor of architecture", "bachelors of architecture", "bachelor of", "b.arch", "sarjana arsitektur", "sarjana teknik", "s1"]
    known_bach_univ = ["budi luhur", "bandung institute of technology", "universitas budi luhur", "universitas tarumanagara", "tarumanagara university", "borobudur university"]
    vocational_kw_list = ["smk", "vocational", "d3", "diploma", "vocational high school", "state vocational"]

    degree_status = []

    for idx_e, edu_line in enumerate(edu_lines):
        level = None
        label = None

        if any(k in edu_line for k in master_kw_list):
            level = 3
            label = "Master"
        elif any(k in edu_line for k in bachelor_kw_list):
            level = 2
            label = "Bachelor"
        elif any(k in edu_line for k in known_bach_univ):
            level = 2
            label = "Bachelor"
        elif any(k in edu_line for k in vocational_kw_list):
            level = 1
            label = "Vocational"

        if level is None:
            continue

        end_idx = find_end_for_entry(edu_lines, idx_e)

        if end_idx is None:
            is_ongoing = False
        else:
            is_ongoing = end_idx >= snapshot_index

        degree_status.append((level, label, is_ongoing, end_idx))

    completed   = [(lv, lb) for lv, lb, og, _ in degree_status if not og]
    ongoing_lst = [(lv, lb) for lv, lb, og, _ in degree_status if og]

    is_graduated = len(completed) > 0

    if completed:
        best_completed = max(completed, key=lambda x: x[0])
        effective_degree_level = best_completed[0]
        effective_degree_label = best_completed[1]
    elif ongoing_lst:
        best_ongoing = max(ongoing_lst, key=lambda x: x[0])
        effective_degree_level = best_ongoing[0]
        effective_degree_label = best_ongoing[1]
    else:
        effective_degree_level = 0
        effective_degree_label = "Unknown"

    if completed:
        best_display = max(completed, key=lambda x: x[0])
        degree = best_display[1]
    elif ongoing_lst:
        best_display = max(ongoing_lst, key=lambda x: x[0])
        degree = best_display[1] + " (Ongoing)"
    else:
        degree = "Unknown"

    # =====================================
    # EDUCATION SCORE
    # =====================================

    if effective_degree_level == 3:
        education_score = 1.0
    elif effective_degree_level == 2:
        education_score = 0.9
    elif effective_degree_level == 1:
        education_score = 0.5
    else:
        education_score = 0.2

    # =====================================
    # MAJOR
    # =====================================

    major_map_list = [
        ("master of architecture", "Architecture (Master)"),
        ("bachelors of architecture", "Architecture"),
        ("bachelor of architecture", "Architecture"),
        ("b.arch", "Architecture"),
        ("arsitektur", "Architecture"),
        ("architectural engineering", "Architectural Engineering"),
        ("interior design", "Interior Design"),
        ("desain interior", "Interior Design"),
        ("civil engineering", "Civil Engineering"),
        ("teknik sipil", "Civil Engineering"),
        ("building drawing", "Building Drawing Techniques"),
        ("computer science", "Computer Science"),
        ("teknik informatika", "Informatics Engineering"),
        ("information technology", "Information Technology"),
        ("information systems", "Information Systems"),
        ("data science", "Data Science"),
        ("statistics", "Statistics"),
        ("mathematics", "Mathematics"),
        ("electrical engineering", "Electrical Engineering"),
        ("mechanical engineering", "Mechanical Engineering"),
        ("industrial engineering", "Industrial Engineering"),
        ("management", "Management"),
        ("business administration", "Business Administration"),
        ("marketing", "Marketing"),
        ("accounting", "Accounting"),
        ("finance", "Finance"),
    ]

    for edu_l in edu_lines:
        for kw, lbl in major_map_list:
            if kw in edu_l:
                major = lbl
                break
        if major != "Unknown":
            break

    if major == "Unknown":
        for kw, lbl in major_map_list:
            if kw in cv_lower:
                major = lbl
                break

    if effective_degree_level == 2:
        education_score = max(0.5, education_score)

    if not is_graduated:
        education_score = round(education_score * 0.6, 3)

    # =====================================
    # JOB TITLE SCORE — DINAMIS
    # =====================================

    job_title_score = score_job_title_dynamic(cv_text, jd_job_titles or [], role_summary)

    # =====================================
    # DEGREE FALLBACK
    # =====================================

    if degree == "Unknown":
        degree_patterns_fallback = {
            "Master": ["magister", "s2", "master of", "m.arch"],
            "Bachelor": ["sarjana", "s1", "bachelor", "b.arch"],
            "Vocational": ["smk", "vocational", "d3", "diploma"],
        }
        for degree_name, keywords in degree_patterns_fallback.items():
            for kw in keywords:
                if kw in cv_lower:
                    degree = degree_name
                    break
            if degree != "Unknown":
                break

    # =====================================
    # GPA
    # =====================================

    gpa_match = re.search(r"(gpa|ipk)\s*[:\-]?\s*(\d\.\d{1,2})", cv_lower)
    if gpa_match:
        gpa = float(gpa_match.group(2))

    if gpa is None:
        gpa_match2 = re.search(r"(\d\.\d{2})\s*/\s*4\.00", cv_lower)
        if gpa_match2:
            gpa = float(gpa_match2.group(1))

    # =====================================
    # GRADUATION YEAR
    # =====================================

    year_match = re.findall(r"20\d{2}", cv_text)
    if year_match:
        graduation_year = max(int(x) for x in year_match)

    # =====================================
    # UNIVERSITY
    # =====================================

    university_keywords = [
        "universitas", "university", "institut teknologi",
        "institute of technology", "college", "academy",
    ]

    for edu_l in edu_lines:
        if any(kw in edu_l for kw in university_keywords):
            for orig_line in lines:
                if edu_l in orig_line.lower():
                    university = orig_line.strip()
                    break
            break

    if university == "Unknown":
        for line in lines:
            lower_line = line.lower()
            if any(kw in lower_line for kw in university_keywords):
                university = line.strip()
                break

    # =====================================
    # RETURN
    # =====================================

    return {
        "name": name,
        "education": education_score,
        "job_title_score": job_title_score,
        "formatting_score": formatting_score,
        "years_experience": years_experience,
        "experience_display": experience_display,
        "skills": skills,
        "degree": degree,
        "major": major,
        "university": university,
        "graduation_year": graduation_year,
        "gpa": gpa,
        "is_graduated": is_graduated,
        "certifications": [],
    }


def _extract_skills_fallback(cv_lower: str) -> list:
    """Fallback skill extraction tanpa referensi JD."""
    common_skills = {
        "AutoCAD": ["autocad", "auto cad"],
        "SketchUp": ["sketchup", "sketch up"],
        "Revit": ["revit"],
        "Python": ["python"],
        "SQL": ["sql"],
        "Excel": ["excel", "microsoft excel"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "Photoshop": ["photoshop", "adobe photoshop"],
        "Illustrator": ["illustrator", "adobe illustrator"],
        "Project Management": ["project management"],
        "AutoCAD": ["autocad"],
    }
    found = set()
    for canonical, aliases in common_skills.items():
        for alias in aliases:
            if alias in cv_lower:
                found.add(canonical)
                break
    return sorted(list(found))
