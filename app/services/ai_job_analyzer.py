import json
from groq import Groq
from fastapi import HTTPException, status

from app.models.job import Job
from app.models.job_seeker_profile import JobSeekerProfile
from app.core.config import settings

# It's recommended to initialize the client once and reuse it.
# You can place this in a core/config file if you prefer.
client = None
if settings.GROQ_API_KEY:
    client = Groq(api_key=settings.GROQ_API_KEY)
else:
    print("Warning: GROQ_API_KEY not found in settings. AI Job Analyzer will be disabled.")


def analyze_job_fit(profile: JobSeekerProfile, job: Job) -> dict:
    """
    Analyzes the fit between a job seeker's profile and a job description using an AI model.
    """
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is not configured. GROQ_API_KEY is missing."
        )

    # 1. Consolidate profile information into a text block for the AI
    profile_text = f"""
    Candidate Skills: {', '.join(profile.skills) if profile.skills else 'N/A'}

    Candidate Experience:
    """
    if profile.experience:
        for exp in profile.experience:
            profile_text += f"- Company: {exp.get('company')}, Title: {exp.get('jobTitle')}, Description: {exp.get('description')}\n"
    else:
        profile_text += "Not provided.\n"

    profile_text += "\nCandidate Education:\n"
    if profile.education:
        for edu in profile.education:
            profile_text += f"- University: {edu.get('university')}, Degree: {edu.get('degree')}\n"
    else:
        profile_text += "Not provided.\n"

    # 2. Consolidate job information
    job_description_text = f"""
    Job Title: {job.title}
    Job Description: {job.description}
    Skills Required: {job.skills_required}
    """

    # 3. Create the prompt for the AI model
    prompt = f"""
    You are an expert AI-powered Applicant Tracking System (ATS) and career coach. Your task is to analyze a candidate's profile against a job description and provide a detailed "Role Fit" and "ATS Score".

    **Candidate Profile:**
    ---
    {profile_text}
    ---

    **Job Description:**
    ---
    {job_description_text}
    ---

    **Instructions:**
    1.  **Role Fit Score (0-100):** Holistically evaluate how well the candidate's experience, skills, and education align with the role's responsibilities.
    2.  **ATS Score (0-100):** Simulate a traditional ATS by scoring the profile based on keyword matching for skills, job titles, and qualifications.
    3.  **Strengths:** Provide a bulleted list of the candidate's key strengths for this role.
    4.  **Areas for Improvement:** Provide a bulleted list of where the candidate's profile is weak or missing qualifications for this job.
    5.  **Keyword Analysis:** List the top 5-10 keywords from the job description and indicate if they were found in the candidate's profile.
    6.  **Summary:** A brief, 2-3 sentence summary of the overall analysis.

    Provide the output in a valid JSON format with the following structure:
    {{
      "role_fit_score": <integer>,
      "ats_score": <integer>,
      "summary": "<string>",
      "strengths": ["<string>", ...],
      "areas_for_improvement": ["<string>", ...],
      "keyword_analysis": [{{ "keyword": "<string>", "found": <boolean> }}, ...]
    }}
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI analysis service failed: {e}",
        )