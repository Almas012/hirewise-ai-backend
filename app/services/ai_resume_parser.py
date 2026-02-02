from langchain_groq import ChatGroq
from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
import json
import re
import os
import ast
from app.core.config import settings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

COLLECTION_NAME = "resumes"


# ---------------------------
# SAFE JSON PARSER
# ---------------------------
def safe_json_parse(text: str) -> dict:
    # 1. Try to extract JSON from Markdown code blocks (case-insensitive, any tag)
    code_block_match = re.search(r"```(?:\w+)?\s*(.*?)\s*```", text, re.DOTALL)
    if code_block_match:
        text = code_block_match.group(1)

    text = text.strip()

    # 2. Find all potential JSON starts (opening braces)
    start_indices = [m.start() for m in re.finditer(r'\{', text)]

    if not start_indices:
        print(f"DEBUG: No JSON braces found. Raw text:\n{text}")
        raise ValueError("No JSON found in AI output")

    # 3. Iterate through potential starts to find valid JSON
    for start_idx in start_indices:
        brace_count = 0
        json_candidate = ""
        for i, char in enumerate(text[start_idx:], start=start_idx):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_candidate = text[start_idx : i + 1]
                    break
        
        if not json_candidate:
            continue

        # Try parsing this candidate
        try:
            return json.loads(json_candidate, strict=False)
        except json.JSONDecodeError:
            # Attempt repairs for common LLM mistakes
            try:
                # Fix trailing commas
                fixed = re.sub(r",\s*([}\]])", r"\1", json_candidate)
                # Fix Python constants
                fixed = fixed.replace("None", "null").replace("True", "true").replace("False", "false")
                return json.loads(fixed, strict=False)
            except json.JSONDecodeError:
                # Last resort: ast.literal_eval for single quotes
                try:
                    return ast.literal_eval(json_candidate)
                except (ValueError, SyntaxError):
                    continue # Try next candidate

    print(f"DEBUG: AI returned invalid JSON. Raw text:\n{text}")
    raise ValueError("AI returned invalid JSON")


# ---------------------------
# NORMALIZATION
# ---------------------------
def normalize_ai_output(ai_output: dict) -> dict:
    # Ensure top-level keys exist with correct types
    ai_output.setdefault("full_name", "")
    ai_output.setdefault("email", None)
    ai_output.setdefault("phone", None)
    ai_output.setdefault("skills", [])
    ai_output.setdefault("experience", [])
    ai_output.setdefault("education", [])

    # Clean up experience: rename 'jobTitle' to 'role' if it appears
    normalized_experience = []
    for exp in ai_output.get("experience", []):
        if isinstance(exp, dict):
            if "jobTitle" in exp:
                exp["role"] = exp.pop("jobTitle")
            # Ensure required keys exist
            exp.setdefault("role", "")
            exp.setdefault("company", "")
            exp.setdefault("duration", "")
            exp.setdefault("description", "")
            normalized_experience.append(exp)
    ai_output["experience"] = normalized_experience

    # Clean up education
    normalized_education = []
    for edu in ai_output.get("education", []):
        if isinstance(edu, dict):
            # Ensure required keys exist
            edu.setdefault("degree", "")
            edu.setdefault("university", "")
            edu.setdefault("year", "")
            edu.setdefault("gpa", None)
            normalized_education.append(edu)
    ai_output["education"] = normalized_education

    # Ensure email is None if empty to avoid validation errors
    if not ai_output.get("email"):
        ai_output["email"] = None

    # Remove keys that are not part of the final schema
    ai_output.pop("projects", None)

    return ai_output


# ---------------------------
# MAIN FUNCTION
# ---------------------------
def parse_resume_with_ai(user_id: int) -> dict:
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text",
        # base_url="http://localhost:11434" # Uncomment for local Ollama
    )

    # Best Practice: Load URLs from environment variables
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    client = QdrantClient(url=qdrant_url)

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
    )

    docs = vector_store.similarity_search(
        query="resume details",
        k=5,
        filter=Filter(
            must=[
                FieldCondition(
                    key="metadata.user_id",
                    match=MatchValue(value=user_id),
                )
            ]
        ),
    )

    if not docs:
        raise ValueError("No resume found for this user")

    context = "\n".join(doc.page_content for doc in docs)

    # Best Practice: Load secrets from environment variables
    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY environment variable not set.")

    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0,
        api_key=settings.GROQ_API_KEY,
    )

    response = llm.invoke(
        f"""
Extract resume details into a valid JSON object.
Return ONLY the JSON object. Do not use markdown.
Use double quotes for all keys and string values.

Schema:
{{
  "full_name": "John Doe",
  "email": "john@example.com",
  "phone": "123-456-7890",
  "skills": ["Python", "SQL", "FastAPI"],
  "experience": [
    {{
      "company": "Tech Corp",
      "role": "Software Engineer",
      "duration": "Jan 2020 - May 2022",
      "description": "Developed and maintained RESTful APIs using Python and FastAPI."
    }}
  ],
  "education": [
    {{
      "university": "State University",
      "degree": "B.S. in Computer Science",
      "year": "2020",
      "gpa": "3.8"
    }}
  ],
  "projects": []
}}

Resume Text:
---
{context}
---
"""
    )

    raw_text = response.content

    ai_output = safe_json_parse(raw_text)
    ai_output = normalize_ai_output(ai_output)

    return ai_output
