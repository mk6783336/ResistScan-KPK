#!/bin/bash
set -e

echo "🧼 Cleaning project and preparing genomes..."
cd ~/ResistScan-KPK

# Activate environment
eval "$(conda shell.bash hook)"
conda activate genomics

# Clean temporary files
rm -f data/raw/genomes/*.zip data/raw/genomes/*.gz
rm -rf data/raw/genomes/temp_* data/raw/genomes/*_pkg data/raw/genomes/reference_genomes

# Ensure pakistan_ncbi exists
mkdir -p data/raw/genomes/pakistan_ncbi

# Move all .fasta and .fna into pakistan_ncbi
find data/raw/genomes -maxdepth 1 -name "*.fasta" -exec mv {} data/raw/genomes/pakistan_ncbi/ \; 2>/dev/null || true
find data/raw/genomes -maxdepth 1 -name "*.fna" -exec mv {} data/raw/genomes/pakistan_ncbi/ \; 2>/dev/null || true

# Rename .fasta → .fna
cd data/raw/genomes/pakistan_ncbi
for f in *.fasta; do
  [ -f "$f" ] && mv "$f" "${f%.fasta}.fna"
done
cd ~/ResistScan-KPK

# Count genomes
GENOME_COUNT=$(ls data/raw/genomes/pakistan_ncbi/*.fna 2>/dev/null | wc -l)
echo "🧬 Found $GENOME_COUNT genomes in pakistan_ncbi/"

if [ "$GENOME_COUNT" -lt 1 ]; then
  echo "❌ No .fna files found. Please add genomes to data/raw/genomes/pakistan_ncbi/"
  exit 1
fi

# Run AMR detection
echo "🔬 Running AMRFinderPlus..."
python scripts/amrfinder_integration.py

# Run analysis
echo "📊 Analyzing results..."
python scripts/analyze_amr_distribution.py

# Launch dashboard
echo "🚀 Launching dashboard at http://localhost:8501"
streamlit run app/final_dashboard.py
