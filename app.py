import io
import pandas as pd
import streamlit as st

from services.parser import extract_text
from services.extractor import extract_candidate_profile
from services.matcher import semantic_similarity

from services.scorer import (
    score_weighted_skill_match,
    score_experience,
    score_education,
    score_job_title,
    compute_score,
)

from services.jd_parser import extract_jd_requirements
from services.settings import ACCEPT_THRESHOLD, REVIEW_THRESHOLD, MIN_EXPERIENCE

st.set_page_config(
    page_title="AI-Powered CV Screening",
    layout="wide",
)

st.title("🤖 AI-Powered CV Screening System")

st.markdown(
    """
    Upload candidate CVs and compare them against the Job Description.
    Scoring is based on **skill match (35%), experience (25%), semantic 
    similarity (15%), education (10%), job title relevance (10%), and 
    CV formatting (5%)**.
    
    > ⚖️ **Bias Mitigation**: Screening is name-blind in scoring — candidates 
    > are evaluated purely on skills, experience, and education. 
    > No demographic signals (gender, age, photo) affect the score.
    """
)

# ─────────────────────────────────────────────────────────────
# JOB DESCRIPTION INPUT
# ─────────────────────────────────────────────────────────────

st.subheader("📋 Job Description")

jd_input_mode = st.radio(
    "How would you like to provide the Job Description?",
    options=["✍️ Type / Paste Text", "📎 Upload File (PDF or DOCX)"],
    horizontal=True,
)

jd_text = ""

if jd_input_mode == "✍️ Type / Paste Text":
    jd_text = st.text_area(
        "Paste the Job Description here",
        height=250,
        placeholder="e.g. We are looking for a Junior Architect with minimum 2 years experience...",
    )
else:
    jd_file = st.file_uploader(
        "Upload Job Description file",
        type=["pdf", "docx"],
        key="jd_upload",
    )
    if jd_file is not None:
        try:
            from services.parser import extract_text_from_pdf, extract_text_from_docx
            file_bytes = jd_file.read()
            fname = jd_file.name.lower()
            if fname.endswith(".pdf"):
                jd_text = extract_text_from_pdf(file_bytes)
            elif fname.endswith(".docx"):
                jd_text = extract_text_from_docx(file_bytes)
            else:
                jd_text = file_bytes.decode("utf-8", errors="ignore")

            if jd_text:
                st.success(f"✅ Job description loaded from **{jd_file.name}**")
                with st.expander("Preview extracted text", expanded=False):
                    st.text(jd_text[:1500] + ("..." if len(jd_text) > 1500 else ""))
            else:
                st.error("Could not extract text from the uploaded JD file.")
        except Exception as e:
            st.error(f"Error reading JD file: {e}")

# ─────────────────────────────────────────────────────────────
# CV UPLOAD
# ─────────────────────────────────────────────────────────────

st.subheader("📁 Candidate CVs")

uploaded_files = st.file_uploader(
    "Upload CVs (PDF or DOCX) — multiple files supported",
    type=["pdf", "docx"],
    accept_multiple_files=True,
)

# ─────────────────────────────────────────────────────────────
# RUN SCREENING
# ─────────────────────────────────────────────────────────────

if st.button("🚀 Run Screening"):

    if not jd_text or len(jd_text.strip()) < 20:
        st.warning("Please provide a Job Description (text or file upload).")
        st.stop()

    if not uploaded_files:
        st.warning("Please upload at least one CV.")
        st.stop()

    with st.spinner("🔍 Analyzing job description with AI..."):
        jd_info = extract_jd_requirements(jd_text)

    # Hard skills only untuk scoring
    hard_skills = jd_info.get("skills", [])
    soft_skills = jd_info.get("soft_skills", [])

    with st.expander("📋 Extracted Job Requirements", expanded=True):
        col1, col2, col3 = st.columns(3)
        col1.metric("Min. Experience", f"{jd_info['minimum_experience']} Years")
        col2.metric("Education", jd_info["education"].title())
        col3.metric("Hard Skills Detected", len(hard_skills))

        st.write("**Required Hard Skills** *(used for scoring)*:", ", ".join(hard_skills) or "None detected")

        if soft_skills:
            st.write("**Soft Skills / Traits** *(for reference only, not scored)*:", ", ".join(soft_skills))

        if jd_info.get("role_summary"):
            st.caption(f"**Role Summary:** {jd_info['role_summary']}")

        if jd_info.get("job_titles"):
            st.write("**Relevant Job Titles:**", ", ".join(jd_info["job_titles"]))

    results = []
    errors = []

    progress_bar = st.progress(0)
    status_text = st.empty()

    for idx, file in enumerate(uploaded_files):

        status_text.text(f"Processing {file.name} ...")

        try:
            cv_text = extract_text(file)

            if not cv_text or len(cv_text.strip()) < 50:
                errors.append(f"⚠️ {file.name}: Could not extract text (possibly a scanned PDF).")
                continue

            # Ekstrak profil — hanya pass hard_skills untuk matching
            candidate = extract_candidate_profile(
                cv_text,
                jd_skills=hard_skills,
                jd_job_titles=jd_info.get("job_titles", []),
                role_summary=jd_info.get("role_summary", ""),
            )

            # Skill score — hanya hard skills
            skill_score = score_weighted_skill_match(
                candidate["skills"],
                hard_skills,
            )

            minimum_exp = jd_info["minimum_experience"] or MIN_EXPERIENCE

            exp_score = score_experience(
                candidate["years_experience"],
                minimum_exp,
            )

            education_score = score_education(candidate["education"])
            job_title_score = score_job_title(candidate["job_title_score"])
            semantic_score = semantic_similarity(cv_text, jd_text)
            formatting_score = candidate.get("formatting_score", 0.5)

            final_score = (
                skill_score       * 35
                + exp_score       * 25
                + semantic_score  * 15
                + education_score * 10
                + job_title_score * 10
                + formatting_score * 5
            )

            candidate_skill_set = {s.lower() for s in candidate["skills"]}
            jd_skill_set = {s.lower() for s in hard_skills}

            matched_skills = sorted(list(candidate_skill_set & jd_skill_set))
            missing_skills = sorted(list(jd_skill_set - candidate_skill_set))

            reasons = []
            if matched_skills:
                reasons.append(f"Matched Skills: {', '.join(matched_skills)}")
            reasons.append(f"Experience: {candidate['experience_display']}")
            if candidate["degree"] != "Unknown":
                reasons.append(f"Degree: {candidate['degree']}")
            if candidate.get("gpa"):
                reasons.append(f"GPA: {candidate['gpa']}")

            # Experience warning jika di bawah minimum
            exp_warning = ""
            if candidate["years_experience"] < minimum_exp:
                exp_warning = f" ⚠️ Below {minimum_exp}yr min"

            below_min_exp = candidate["years_experience"] < minimum_exp

            if final_score >= ACCEPT_THRESHOLD:
                if below_min_exp:
                    # Check compensating factors: Master degree or very high skill score
                    has_master = candidate.get("degree", "").lower() in ["master", "s2", "magister"]
                    high_skill = skill_score >= 0.70
                    if has_master or high_skill:
                        recommendation = "✅ ACCEPT (exp. below min — compensated)"
                    else:
                        recommendation = "⚠️ REVIEW (below min. experience)"
                else:
                    recommendation = "✅ ACCEPT"
            elif final_score >= REVIEW_THRESHOLD:
                recommendation = "⚠️ REVIEW"
            else:
                recommendation = "❌ REJECT"

            grad_display = "✅ Lulus" if candidate.get("is_graduated", True) else "⚠️ Belum Lulus"

            results.append({
                "File": file.name,
                "Candidate": candidate["name"],
                "Experience": candidate["experience_display"] + exp_warning,
                "Degree": candidate["degree"],
                "Graduated": grad_display,
                "Major": candidate["major"],
                "University": candidate["university"],
                "GPA": candidate.get("gpa") or "-",
                "Skills": ", ".join(candidate["skills"]),
                "Matched Skills": ", ".join(matched_skills),
                "Missing Skills": ", ".join(missing_skills),
                "Skill Score": round(skill_score * 100, 2),
                "Experience Score": round(exp_score * 100, 2),
                "Education Score": round(education_score * 100, 2),
                "Job Title Score": round(job_title_score * 100, 2),
                "Semantic Score": round(semantic_score * 100, 2),
                "Formatting Score": round(formatting_score * 100, 2),
                "Final Score": round(final_score, 2),
                "Recommendation": recommendation,
                "Reason": " | ".join(reasons),
            })

        except Exception as e:
            errors.append(f"❌ {file.name}: {str(e)}")

        progress_bar.progress((idx + 1) / len(uploaded_files))

    status_text.empty()

    if errors:
        st.subheader("⚠️ Processing Errors")
        for err in errors:
            st.warning(err)

    if not results:
        st.error("No candidates were successfully processed.")
        st.stop()

    df = pd.DataFrame(results)
    df = df.sort_values(by="Final Score", ascending=False).reset_index(drop=True)
    df.insert(0, "Rank", range(1, len(df) + 1))

    st.success(f"✅ Successfully screened {len(df)} candidate(s).")

    # ── Experience summary ─────────────────────────────────────
    below_min = df[df["Experience"].str.contains("⚠️", na=False)]
    if not below_min.empty:
        st.warning(
            f"⚠️ **{len(below_min)} candidate(s) below minimum experience ({jd_info['minimum_experience']} years):** "
            + ", ".join(below_min["Candidate"].tolist())
        )

    st.subheader("🏆 Candidate Ranking")
    st.dataframe(df, use_container_width=True)

    st.subheader("🥇 Top Candidates")
    st.dataframe(df.head(3), use_container_width=True)

    st.subheader("📊 Score Breakdown")
    chart_df = df[
        [
            "Candidate",
            "Skill Score",
            "Experience Score",
            "Education Score",
            "Job Title Score",
            "Semantic Score",
            "Formatting Score",
        ]
    ].set_index("Candidate")
    st.bar_chart(chart_df)

    top = df.iloc[0]
    st.subheader("🥇 Best Candidate")
    st.info(
        f"""
**Candidate:** {top['Candidate']}

**Experience:** {top['Experience']}  |  **Degree:** {top['Degree']}  |  **Graduated:** {top['Graduated']}  |  **Major:** {top['Major']}

**Matched Skills:** {top['Matched Skills']}

**Final Score:** {top['Final Score']}  —  {top['Recommendation']}
"""
    )

    import io as _io
    xlsx_buffer = _io.BytesIO()
    with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Candidate Ranking")
    xlsx_bytes = xlsx_buffer.getvalue()

    st.download_button(
        label="📥 Download Ranking XLSX",
        data=xlsx_bytes,
        file_name="candidate_ranking.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
