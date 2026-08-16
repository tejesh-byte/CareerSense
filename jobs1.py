import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import re
from sklearn.feature_extraction.text import TfidfVectorizer

def clean_experience(experience):
    numbers = re.findall(r"\d+", str(experience))
    return [int(numbers[0]), int(numbers[-1])] if numbers else [0, 0]

def normalize_skill(skill):
    skill = str(skill).lower().strip()
    skill = re.sub(r"[^a-z0-9+#.\- ]", "", skill)
    return skill

def extract_skills(text):
    text = str(text).lower()
    parts = re.split(r"[,|;/]+", text)

    skills = set()

    for part in parts:
        skill = normalize_skill(part)

        if skill:
            skills.add(skill)

    return skills

data = pd.read_csv("jobs_info.csv")

data["Experience Range"] = data["Job Experience"].apply(clean_experience)

skills_vectorizer = TfidfVectorizer(ngram_range=(1, 2))
title_vectorizer = TfidfVectorizer(ngram_range=(1, 2))

tfidf_skills = skills_vectorizer.fit_transform(
    data["Key Skills"].fillna("")
)

tfidf_titles = title_vectorizer.fit_transform(
    data["Job Title"].fillna("")
)

def experience_similarity(candidate_exp, job_exp_range):
    minimum = job_exp_range[0]
    maximum = job_exp_range[1]

    if minimum == 0:
        return 1

    if candidate_exp < minimum:
        return max(0, 1 - (minimum - candidate_exp) / minimum)

    if candidate_exp > maximum:
        return max(0, 1 - (candidate_exp - maximum) / candidate_exp)

    return 1

def find_skill_gaps(candidate_skills, required_skills):

    candidate = extract_skills(candidate_skills)
    required = extract_skills(required_skills)

    matched = []
    missing = []

    for skill in required:

        found = False

        for candidate_skill in candidate:

            if (
                skill == candidate_skill
                or skill in candidate_skill
                or candidate_skill in skill
            ):
                found = True
                break

        if found:
            matched.append(skill)
        else:
            missing.append(skill)

    return matched, missing

def recommend_jobs(query_skills, query_title, query_experience):

    query_skills = str(query_skills)
    query_title = str(query_title)

    query_skills_vec = skills_vectorizer.transform(
        [query_skills]
    )

    query_title_vec = title_vectorizer.transform(
        [query_title]
    )

    skills_similarity = cosine_similarity(
        query_skills_vec,
        tfidf_skills
    ).flatten()

    title_similarity = cosine_similarity(
        query_title_vec,
        tfidf_titles
    ).flatten()

    experience_scores = np.array([
        experience_similarity(
            query_experience,
            experience_range
        )
        for experience_range in data["Experience Range"]
    ])

    combined_score = (
        skills_similarity * 0.50
        + title_similarity * 0.30
        + experience_scores * 0.20
    )

    indices = np.argsort(-combined_score)[:10]

    results = data.iloc[indices].copy()

    results["Match Score"] = (
        combined_score[indices] * 100
    ).round(1)

    results["Skills Match"] = (
        skills_similarity[indices] * 100
    ).round(1)

    results["Role Match"] = (
        title_similarity[indices] * 100
    ).round(1)

    results["Experience Match"] = (
        experience_scores[indices] * 100
    ).round(1)

    skill_gaps = []
    matched_skills = []

    for _, job in results.iterrows():

        matched, missing = find_skill_gaps(
            query_skills,
            job["Key Skills"]
        )

        matched_skills.append(
            ", ".join(matched) if matched else "None identified"
        )

        skill_gaps.append(
            ", ".join(missing) if missing else "No major skill gaps"
        )

    results["Matched Skills"] = matched_skills
    results["Skill Gaps"] = skill_gaps

    return results.to_dict(orient="records")