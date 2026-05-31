import re
import json

from services.llm import call_llm


def extract_jd_requirements_llm(jd_text: str) -> dict:
    prompt = f"""You are an expert HR analyst. Extract structured requirements from this job description.

Return ONLY valid JSON (no markdown, no explanation) with this exact structure:
{{
  "hard_skills": ["skill1", "skill2", ...],
  "soft_skills": ["soft1", "soft2", ...],
  "minimum_experience": <integer years, 0 if not stated>,
  "education": "<bachelor|master|diploma|unknown>",
  "job_titles": ["relevant job title 1", "relevant job title 2"],
  "role_summary": "<one sentence summary of the role>"
}}

Rules:
- hard_skills: ONLY technical tools, software, and domain-specific competencies that can be verified in a CV (e.g. "AutoCAD", "Revit", "SketchUp", "technical drawing", "3D modeling", "project management"). These will be used for keyword matching.
  - Use EXACT canonical software names with correct casing: "AutoCAD", "SketchUp", "Revit", "Lumion", "Enscape", "V-Ray", "Photoshop", "Illustrator", "3ds Max", "Blender", "Power BI", "Tableau".
  - When a JD phrase combines two concepts joined by "and" or "/", treat them as ONE skill only if they're inseparable (e.g. "building codes and regulatory standards" → ONE skill: "building codes"). Do NOT split into two separate skills.
  - Do NOT include soft skills, interpersonal traits, or vague qualities here.
- soft_skills: Behavioral/personality traits mentioned (e.g. "communication", "creativity", "problem solving", "leadership"). These are listed separately and NOT used for keyword scoring.
- minimum_experience: Minimum years of experience required. Return 0 if not mentioned.
- education: Minimum education level. One of: bachelor, master, diploma, unknown.
- job_titles: Job titles relevant/matching for this role.
- role_summary: Brief one-sentence summary of the role.

Job Description:
{jd_text[:3000]}"""

    try:
        raw = call_llm(prompt).strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        parsed = json.loads(raw)
        return {
            "skills": parsed.get("hard_skills", []),
            "soft_skills": parsed.get("soft_skills", []),
            "minimum_experience": int(parsed.get("minimum_experience", 0)),
            "education": parsed.get("education", "unknown").lower(),
            "job_titles": parsed.get("job_titles", []),
            "role_summary": parsed.get("role_summary", ""),
        }
    except Exception as e:
        print(f"[jd_parser] LLM failed: {e}, falling back to regex")
        return _regex_fallback(jd_text)


def _regex_fallback(jd_text: str) -> dict:
    jd_lower = jd_text.lower()

    generic_skills_map = {
        "AutoCAD": ["autocad", "auto cad"],
        "SketchUp": ["sketchup", "sketch up"],
        "Revit": ["revit"],
        "Lumion": ["lumion"],
        "Enscape": ["enscape"],
        "V-Ray": ["v-ray", "vray"],
        "D5 Render": ["d5 render", "d5render"],
        "Photoshop": ["photoshop", "adobe photoshop"],
        "Illustrator": ["illustrator", "adobe illustrator"],
        "Twinmotion": ["twinmotion"],
        "3D Modeling": ["3d modeling", "3d modelling", "3d visualization"],
        "Technical Drawing": ["technical drawing", "drafting"],
        "Project Management": ["project management"],
        "Python": ["python"],
        "SQL": ["sql"],
        "Excel": ["excel", "microsoft excel"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "JavaScript": ["javascript"],
        "React": ["react", "reactjs"],
        "Docker": ["docker"],
        "AWS": ["aws", "amazon web services"],
        "Git": ["git"],
    }

    detected = []
    for canonical, aliases in generic_skills_map.items():
        for alias in aliases:
            if alias in jd_lower:
                detected.append(canonical)
                break

    minimum_experience = 0
    patterns = [
        r"minimum\s+(\d+)\s+years?",
        r"min\.?\s+(\d+)\s+years?",
        r"at\s+least\s+(\d+)\s+years?",
        r"(\d+)\+\s*years?\s+(?:of\s+)?experience",
        r"(\d+)\s+years?\s+(?:of\s+)?experience",
        r"(\d+)\s+tahun\s+pengalaman",
        r"(\d+)\s+tahun",
        r"(\d+)\+?\s+years?",
    ]
    for pattern in patterns:
        match = re.search(pattern, jd_lower)
        if match:
            minimum_experience = int(match.group(1))
            break

    education = "unknown"
    if any(k in jd_lower for k in ["master", "s2", "magister"]):
        education = "master"
    elif any(k in jd_lower for k in ["bachelor", "s1", "degree in", "sarjana", "b.arch"]):
        education = "bachelor"
    elif any(k in jd_lower for k in ["diploma", "d3", "associate"]):
        education = "diploma"

    return {
        "skills": detected,
        "soft_skills": [],
        "minimum_experience": minimum_experience,
        "education": education,
        "job_titles": [],
        "role_summary": "",
    }


def extract_jd_requirements(jd_text: str) -> dict:
    return extract_jd_requirements_llm(jd_text)
