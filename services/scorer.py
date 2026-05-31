# ─────────────────────────────────────────────────────────────
# scorer.py — adaptive weighted scoring
# ─────────────────────────────────────────────────────────────

# Skill category classifier — untuk adaptive weight
_TOOL_KEYWORDS = [
    "autocad", "sketchup", "revit", "lumion", "enscape", "v-ray", "vray",
    "d5 render", "twinmotion", "photoshop", "illustrator", "indesign",
    "python", "sql", "r", "tableau", "power bi", "excel", "powerbi",
    "tensorflow", "pytorch", "spark", "docker", "kubernetes", "git",
    "javascript", "react", "node", "java", "aws", "gcp", "azure",
    "salesforce", "hubspot", "figma", "blender", "3ds max", "maya",
]

_DOMAIN_KEYWORDS = [
    "technical drawing", "drafting", "3d modeling", "3d visualization",
    "project management", "site supervision", "construction management",
    "building codes", "structural design", "landscape architecture",
    "machine learning", "deep learning", "data analysis", "data science",
    "financial modeling", "accounting", "auditing", "seo", "copywriting",
]


def _classify_skill_weight(skill: str) -> int:
    """
    Adaptive weight berdasarkan kategori skill:
    - Software/tool spesifik  → 25
    - Domain/technical skill  → 15
    - Lainnya (general)       → 8
    """
    s = skill.lower()
    for kw in _TOOL_KEYWORDS:
        if kw in s:
            return 25
    for kw in _DOMAIN_KEYWORDS:
        if kw in s:
            return 15
    return 8


def score_weighted_skill_match(
    candidate_skills: list,
    jd_skills: list,
) -> float:
    """
    Weighted skill match — bobot tiap skill ditentukan adaptif
    berdasarkan kategorinya (tool/domain/general).
    Hanya menggunakan hard_skills dari JD (bukan soft skills).
    """
    if not jd_skills:
        return 0.0

    candidate_set = {s.lower() for s in candidate_skills}
    total_weight = 0
    matched_weight = 0

    for skill in jd_skills:
        weight = _classify_skill_weight(skill)
        total_weight += weight
        if skill.lower() in candidate_set:
            matched_weight += weight

    if total_weight == 0:
        return 0.0

    return matched_weight / total_weight


def score_skill_match(
    candidate_skills: list,
    jd_skills: list,
) -> float:
    """Simple unweighted skill match (fallback)."""
    if not jd_skills:
        return 0.0
    candidate_set = {s.lower() for s in candidate_skills}
    jd_set = {s.lower() for s in jd_skills}
    matched = candidate_set & jd_set
    return len(matched) / len(jd_set)


def score_experience(
    years: float,
    minimum_years: int,
) -> float:
    """
    Strict experience scoring:
    - >= minimum        → 1.0
    - >= minimum * 0.75 → partial (0.5 ~ 0.99), linear ramp
    - < minimum * 0.75  → heavy penalty (0.0 ~ 0.49), steeper ramp
    
    Contoh dengan minimum 2 tahun:
    - 2.0 tahun  → 1.0
    - 1.8 tahun  → ~0.9   (90% dari minimum, masih ramp wajar)
    - 1.5 tahun  → 0.5    (75% threshold — batas bawah ramp normal)
    - 1.0 tahun  → ~0.25  (heavy penalty zone)
    - 0.0 tahun  → 0.0
    """
    if minimum_years <= 0:
        return 1.0

    if years >= minimum_years:
        return 1.0

    threshold = minimum_years * 0.75

    if years >= threshold:
        # Ramp normal: 0.5 → 1.0
        ratio = (years - threshold) / (minimum_years - threshold)
        return 0.5 + ratio * 0.5
    else:
        # Heavy penalty zone: 0.0 → 0.5
        ratio = years / threshold if threshold > 0 else 0
        return ratio * 0.5


def score_education(education_score: float) -> float:
    return education_score


def score_job_title(job_title_score: float) -> float:
    return job_title_score


def compute_score(
    skill_score: float,
    exp_score: float,
    semantic_score: float,
    education_score: float,
    job_title_score: float,
) -> float:
    final_score = (
        skill_score      * 0.35
        + exp_score      * 0.25
        + semantic_score * 0.15
        + education_score * 0.10
        + job_title_score * 0.10
    )
    return round(final_score * 100, 2)
