$root = "c:\Users\gauta\Desktop\Hackathon_Track1"
$nested = "$root\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"

# Create directories
New-Item -ItemType Directory -Force -Path "$root\src"
New-Item -ItemType Directory -Force -Path "$root\scripts"
New-Item -ItemType Directory -Force -Path "$root\data\raw"
New-Item -ItemType Directory -Force -Path "$root\data\processed"
New-Item -ItemType Directory -Force -Path "$root\data\output"
New-Item -ItemType Directory -Force -Path "$root\docs"

# Move files
Move-Item -LiteralPath "$nested\preprocess.py" -Destination "$root\src\"
Move-Item -LiteralPath "$nested\rank.py" -Destination "$root\src\"

Move-Item -LiteralPath "$nested\validate_and_submit.ps1" -Destination "$root\scripts\"
Move-Item -LiteralPath "$nested\validate_submission.py" -Destination "$root\scripts\"

Move-Item -LiteralPath "$nested\candidates.jsonl" -Destination "$root\data\raw\"
Move-Item -LiteralPath "$nested\sample_candidates.json" -Destination "$root\data\raw\"
Move-Item -LiteralPath "$nested\job_desc.md" -Destination "$root\data\raw\"
Move-Item -LiteralPath "$nested\candidate_schema.json" -Destination "$root\data\raw\"

Move-Item -LiteralPath "$nested\features.parquet" -Destination "$root\data\processed\"
Move-Item -LiteralPath "$nested\jd_embedding.npy" -Destination "$root\data\processed\"
Move-Item -LiteralPath "$nested\candidate_embeddings.npy" -Destination "$root\data\processed\"

Move-Item -LiteralPath "$nested\team_hybrid_ranker.csv" -Destination "$root\data\output\"
Move-Item -LiteralPath "$nested\sample_submission.csv" -Destination "$root\data\output\"

Move-Item -LiteralPath "$nested\README.md" -Destination "$root\docs\"
Move-Item -LiteralPath "$nested\redrob_signal.md" -Destination "$root\docs\"
Move-Item -LiteralPath "$nested\sub_spec.md" -Destination "$root\docs\"
Move-Item -LiteralPath "$nested\submission_metadata_template.yaml" -Destination "$root\docs\"

# Move top level docs
Move-Item -LiteralPath "$root\FINAL_ARCHITECTURE_FLOW.md" -Destination "$root\docs\"
Move-Item -LiteralPath "$root\HACKATHON_MASTER_DOCUMENT.md" -Destination "$root\docs\"
Move-Item -LiteralPath "$root\honeypot_catalog.md" -Destination "$root\docs\"

# Remove nested dirs
Remove-Item -LiteralPath "$root\[PUB] India_runs_data_and_ai_challenge" -Recurse -Force
