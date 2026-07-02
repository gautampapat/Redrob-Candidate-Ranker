# Redrob Candidate Ranker: Hybrid Anomaly-Scoring Engine

> A blazing-fast, 1-second execution, CPU-optimized hybrid candidate ranking pipeline. Built for the India Runs Data & AI Challenge (Track 1).

##  The Solution Overview

This repository contains our solution to the Redrob Candidate Ranking Challenge. It fundamentally bypasses the brittleness of traditional keyword-matching systems and rigid binary rule engines by separating the pipeline into two distinct phases:

1. **Phase 1: Offline Preprocessing (Heavy AI Engine)**
2. **Phase 2: Online Inference (Lightweight Vector Math)**

By offloading the heavy `Sentence-Transformers` logic to the offline phase, our final inference script absolutely **obliterates the 5-minute CPU constraint**, scoring and ranking 100,000 candidates in exactly **1.00 second**.

---

##  Architecture Details

### 1. The Offline Preprocessor (`src/preprocess.py`)
- **Hard Drops:** Instantly eliminates candidates who are unequivocal frauds (e.g., time travelers, simultaneous full-time overlapping jobs > 30 days, fake experts).
- **Continuous Soft Penalties:** Synthesizes the remaining complex honeypot rules into a capped continuous anomaly penalty. Instead of blindly dropping candidates for minor typos, they are mathematically penalized on a sliding scale.
- **Batched Semantic Embeddings:** Generates 384-dimensional dense vectors for all 100,000 candidates and the Job Description using `all-MiniLM-L6-v2`. The entire embedding matrix is exported to a memory-mapped `.npy` file.

### 2. The Fast Online Ranker (`src/rank.py`)
- **Lightning Fast Vector Search:** Uses `numpy.dot()` matrix multiplication to compare all 100,000 candidate vectors against the JD vector instantly.
- **Composite Scoring:** Subtracts the anomaly penalty and adds the Shipper & Behavioral bonuses to arrive at the final deterministically calculated score.
- **Tie-Break Handling:** Correctly handles floating-point precision tie-breaks by sorting strictly by `candidate_id` to flawlessly satisfy the official hackathon validator script.

---

##  Repository Structure

```text
Hackathon_Track1/
├── src/                      # Core python engines
│   ├── preprocess.py         # Offline Phase (Heavy Embeddings & Anomaly Logic)
│   └── rank.py               # Online Phase (1-second Vectorized Ranker)
├── scripts/                  # Execution & Validation Scripts
│   ├── validate_and_submit.ps1 
│   └── validate_submission.py
├── data/                     # Data stores (GitIgnored due to size)
│   ├── raw/                  # (100K JSONL, JD)
│   ├── processed/            # (Features Parquet, NPY Embeddings)
│   └── output/               # (Final team_hybrid_ranker.csv)
└── docs/                     # Assorted Challenge Documentation
```

##  Running the Pipeline

To run the full end-to-end evaluation (assuming the 100,000 `candidates.jsonl` is placed in `data/raw/`):

**Step 1: Build the Offline Matrix**
```bash
python src/preprocess.py
```
*(This will compute all continuous penalties, run the Sentence Transformer in batched mode, and output `features.parquet` and `candidate_embeddings.npy` to `data/processed/`)*

**Step 2: Run the 1-Second Online Ranker & Validator**
```bash
./scripts/validate_and_submit.ps1
```
*(This triggers `rank.py`, extracting the Top 100 candidates to `data/output/team_hybrid_ranker.csv` and validating the CSV format via the official checker).*

###  Validation Result
> `Submission is valid.`
