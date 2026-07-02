import json
import pandas as pd
import numpy as np
from datetime import datetime
from sentence_transformers import SentenceTransformer
import os
import re
from itertools import combinations

# CONFIGURATION
MODEL_NAME = 'all-MiniLM-L6-v2'
HACKATHON_DATE = datetime(2024, 6, 1) # Reference date for "current"
DATA_DIR = r"c:\Users\gauta\Desktop\Hackathon_Track1"
INPUT_FILE = os.path.join(DATA_DIR, "data", "raw", "candidates.jsonl") # Production 100K dataset
OUTPUT_PARQUET = os.path.join(DATA_DIR, "data", "processed", "features.parquet")
OUTPUT_JD_EMB = os.path.join(DATA_DIR, "data", "processed", "jd_embedding.npy")
JD_FILE = os.path.join(DATA_DIR, "data", "raw", "job_desc.md")

# TECH RELEASE DATES (Sample for H037)
TECH_RELEASE_YEAR = {
    "kubernetes": 2014,
    "docker": 2013,
    "tensorflow": 2015,
    "react": 2013,
    "chatgpt": 2022
}

def parse_date(d_str):
    if not d_str:
        return HACKATHON_DATE
    try:
        return datetime.strptime(d_str, "%Y-%m-%d")
    except:
        return HACKATHON_DATE

def normalize(text):
    return str(text).lower().strip() if text else ""

print("Loading Sentence Transformer Model (This may take a minute...)")
model = SentenceTransformer(MODEL_NAME)

# 1. GENERATE JOB DESCRIPTION EMBEDDING
print(f"Reading JD from {JD_FILE}")
with open(JD_FILE, "r", encoding="utf-8") as f:
    jd_text = f.read()
jd_emb = model.encode(jd_text)
np.save(OUTPUT_JD_EMB, jd_emb)
print(f"Saved JD embedding to {OUTPUT_JD_EMB}")

# 2. PROCESS CANDIDATES
print(f"Reading candidates from {INPUT_FILE}")

def load_candidates(filepath):
    if filepath.endswith(".json"):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    elif filepath.endswith(".jsonl"):
        cands = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    cands.append(json.loads(line))
        return cands
    return []

candidates = load_candidates(INPUT_FILE)
print(f"Loaded {len(candidates)} candidates.")

features = []
text_to_embed_list = []

for c in candidates:
    c_id = c.get("candidate_id")
    profile = c.get("profile", {})
    history = c.get("career_history", [])
    skills = c.get("skills", [])
    signals = c.get("redrob_signals", {})
    certs = c.get("certifications", [])
    
    # --- HARD DROPS (-999) ---
    is_hard_drop = False
    
    # 1. Fake Expert: proficiency == expert AND duration_months == 0
    for s in skills:
        if normalize(s.get("proficiency")) == "expert" and s.get("duration_months", 0) == 0:
            is_hard_drop = True
            break
            
    # 2. Overlapping Jobs > 30 days
    intervals = []
    for j in history:
        s_date = parse_date(j.get("start_date"))
        e_date = parse_date(j.get("end_date"))
        intervals.append((s_date, e_date))
    intervals.sort()
    for (s1, e1), (s2, e2) in zip(intervals, intervals[1:]):
        if e1 > s2 and (e1 - s2).days > 30:
            is_hard_drop = True
            break

    # 3. Time Traveler: Using account age / career length vs logical human age
    # Since we don't have birth_date, we just check if total_exp > 40 years as a hard limit.
    exp_yrs = profile.get("years_of_experience", 0)
    if exp_yrs > 40:
        is_hard_drop = True

    if is_hard_drop:
        features.append({"candidate_id": c_id, "anomaly_penalty": 999.0, "shipper_bonus": 0.0, "github_score": -1, "endorsements": 0})
        text_to_embed_list.append("")
        continue
        
    # --- CONTINUOUS ANOMALY SCORING ---
    penalty = 0.0
    
    # H035: Skill duration > total experience
    for s in skills:
        skill_yrs = s.get("duration_months", 0) / 12.0
        if skill_yrs > exp_yrs + 0.5:
            penalty += min(max(0, skill_yrs - exp_yrs - 0.5) * 0.05, 0.2)
            
    # H066: Sum of job durations vs total exp
    sum_job_yrs = sum(j.get("duration_months", 0) for j in history) / 12.0
    penalty += min(abs(sum_job_yrs - exp_yrs) * 0.02, 0.1)
    
    # H011: Duration mismatch (stated months vs calculated months)
    for j in history:
        calc_months = (parse_date(j.get("end_date")).year - parse_date(j.get("start_date")).year) * 12
        stated_months = j.get("duration_months", 0)
        penalty += min(max(0, abs(calc_months - stated_months) - 2) * 0.01, 0.1)
        
    # Cross-field Mismatches
    cur_job = next((j for j in history if j.get("is_current")), None)
    if cur_job:
        if normalize(cur_job.get("company")) != normalize(profile.get("current_company")):
            penalty += 0.05
        if normalize(cur_job.get("title")) != normalize(profile.get("current_title")):
            penalty += 0.05
            
    # H063: Salary Min > Max (Fix the typo, apply soft penalty)
    sal = signals.get("expected_salary_range_inr_lpa", {})
    sal_min = sal.get("min", 0)
    sal_max = sal.get("max", 0)
    if sal_min > sal_max:
        penalty += 0.05
        sal_min, sal_max = sal_max, sal_min # Swap them
        
    # Salary out of band [20, 40]
    if sal_min > 40 or sal_max < 20:
        penalty += 0.3
    elif sal_min < 20 or sal_max > 40:
        penalty += 0.15
        
    # Location Mismatch
    if not signals.get("willing_to_relocate", False) and normalize(profile.get("location")) not in ["pune", "noida"]:
        penalty += 0.4
        
    # Behavioral
    rr = signals.get("recruiter_response_rate", 0.0)
    if rr != -1:
        penalty += 0.1 * (1.0 - rr)
        
    np_days = signals.get("notice_period_days", 0)
    if np_days > 90:
        penalty += 0.05
        
    # Tech release pre-dating
    for s in skills:
        n = normalize(s.get("name"))
        if n in TECH_RELEASE_YEAR:
            skill_yrs = s.get("duration_months", 0) / 12.0
            implied_start = HACKATHON_DATE.year - skill_yrs
            if implied_start < TECH_RELEASE_YEAR[n]:
                penalty += 0.2
                
    penalty = min(penalty, 0.5) # Cap soft penalties at 0.5
    
    # --- BONUSES ---
    shipper_bonus = 0.0
    all_text = " ".join([j.get("description", "") for j in history]).lower()
    prod_keywords = ["production", "deployed", "scaled", "shipped"]
    prod_score = sum(1 for kw in prod_keywords if kw in all_text)
    shipper_bonus = min(0.05 * prod_score, 0.2)
    
    # --- TEXT EMBEDDING ---
    text_to_embed = f"Role: {profile.get('current_title', '')}. "
    text_to_embed += f"Industry: {profile.get('current_industry', '')}. "
    text_to_embed += f"Summary: {profile.get('summary', '')}. "
    text_to_embed += f"Experience: {all_text[:1000]}"
    
    text_to_embed_list.append(text_to_embed)
    features.append({
        "candidate_id": c_id,
        "anomaly_penalty": penalty,
        "shipper_bonus": shipper_bonus,
        "github_score": signals.get("github_activity_score", -1),
        "endorsements": sum(s.get("endorsements", 0) for s in skills)
    })

print("Generating Embeddings for all candidates (Batched)...", flush=True)
emb_matrix = model.encode(text_to_embed_list, batch_size=512, show_progress_bar=True)

print("Converting to DataFrame...", flush=True)
df = pd.DataFrame(features)
df.to_parquet(OUTPUT_PARQUET, index=False)
print(f"Saved {len(df)} records to {OUTPUT_PARQUET}", flush=True)

np.save(os.path.join(DATA_DIR, "data", "processed", "candidate_embeddings.npy"), emb_matrix)
print(f"Saved {emb_matrix.shape} embeddings matrix.")
print("Pre-processing complete!")
