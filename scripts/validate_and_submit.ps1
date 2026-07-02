# Execution script for Hackathon Track 1
# This script runs the fast online ranker and then runs the official validator to guarantee Stage 1 compliance.

echo "=========================================="
echo " Starting Hybrid Candidate Ranker Pipeline"
echo "=========================================="

echo "[1/2] Running Online Engine (rank.py)..."
python src/rank.py
if ($LASTEXITCODE -ne 0) {
    echo "ERROR: rank.py failed!"
    exit 1
}

echo "[2/2] Validating Output CSV format..."
python scripts/validate_submission.py data/output/team_hybrid_ranker.csv
if ($LASTEXITCODE -ne 0) {
    echo "ERROR: Validation failed!"
    exit 1
}

echo "=========================================="
echo " SUCCESS! team_hybrid_ranker.csv is ready for submission."
echo "=========================================="
