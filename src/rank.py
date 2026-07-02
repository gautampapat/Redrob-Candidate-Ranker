import pandas as pd
import numpy as np
import os
import csv

TEAM_ID = "team_hybrid_ranker"
DATA_DIR = r"c:\Users\gauta\Desktop\Hackathon_Track1"
PARQUET_FILE = os.path.join(DATA_DIR, "data", "processed", "features.parquet")
EMB_FILE = os.path.join(DATA_DIR, "data", "processed", "candidate_embeddings.npy")
JD_EMB_FILE = os.path.join(DATA_DIR, "data", "processed", "jd_embedding.npy")
OUTPUT_CSV = os.path.join(DATA_DIR, "data", "output", f"{TEAM_ID}.csv")

print("Starting Fast Online Ranker (Hybrid Engine)...")

# 1. LOAD DATA
df = pd.read_parquet(PARQUET_FILE)
cand_embs = np.load(EMB_FILE, mmap_mode='r')
jd_emb = np.load(JD_EMB_FILE)

# 2. COMPUTE SEMANTIC SCORE (Cosine Similarity)
jd_norm = np.linalg.norm(jd_emb)
if jd_norm > 0: 
    jd_emb = jd_emb / jd_norm
cand_norms = np.linalg.norm(cand_embs, axis=1)
cand_norms[cand_norms == 0] = 1.0
cand_embs_norm = cand_embs / cand_norms[:, np.newaxis]

semantic_scores = np.dot(cand_embs_norm, jd_emb)
df['semantic_score'] = semantic_scores

# 3. APPLY HYBRID BONUSES AND PENALTIES
# Continuous behavioral modifiers
df['github_bonus'] = np.where(df['github_score'] > 0, (df['github_score'] / 100.0) * 0.1, 0.0)
df['endorsement_bonus'] = np.minimum(df['endorsements'], 50) / 50.0 * 0.1

df['final_score'] = df['semantic_score'] - df['anomaly_penalty'] + df['shipper_bonus'] + df['github_bonus'] + df['endorsement_bonus']

# Drop the fatal anomalies (anomaly_penalty == 999.0)
df = df[df['anomaly_penalty'] < 900.0]

# 4. SORT AND SELECT TOP 100
df['final_score'] = df['final_score'].round(4)
top100 = df.sort_values(by=['final_score', 'candidate_id'], ascending=[False, True]).head(100).reset_index(drop=True)

# 5. GENERATE OUTPUT
with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["candidate_id", "rank", "score", "reasoning"])
    
    for rank, row in top100.iterrows():
        rank_val = int(rank) + 1
        score_val = round(float(row['final_score']), 4)
        c_id = row['candidate_id']
        
        # Deterministic reasoning assembler
        reason = f"Selected for strong semantic alignment ({row['semantic_score']:.2f}). "
        if row['shipper_bonus'] > 0:
            reason += "Proven production engineering background. "
        if row['github_bonus'] > 0:
            reason += f"High open-source engagement. "
        if row['anomaly_penalty'] < 0.05:
            reason += "Clean, highly verified profile history."
        elif row['anomaly_penalty'] < 0.2:
            reason += "Profile mathematically overcomes minor data irregularities."
            
        writer.writerow([c_id, rank_val, score_val, reason.strip()])

print(f"Done! Extracted Top 100 candidates. Output saved to {OUTPUT_CSV}")
