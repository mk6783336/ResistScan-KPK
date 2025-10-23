#!/bin/bash
set -e

echo "➕ Downloading additional high-quality genomes (Complete/Chromosome level)..."

# Function to download by assembly level
download_by_level() {
    local species="$1"
    local name="$2"
    echo "📥 $species (Complete/Chromosome)..."
    datasets download genome taxon "$species" \
        --assembly-source refseq \
        --assembly-level complete,chromosome \
        --filename "${name}_complete.zip"
    
    unzip -o "${name}_complete.zip" -d "${name}_complete_pkg"
    find "${name}_complete_pkg" -name "*.fna" -exec mv {} pakistan_ncbi/ \; 2>/dev/null || true
    rm -rf "${name}_complete.zip" "${name}_complete_pkg"
}

# Add more genomes
download_by_level "Escherichia coli" "ecoli"
download_by_level "Klebsiella pneumoniae" "klebsiella"
download_by_level "Salmonella enterica" "salmonella"

echo "✅ Additional genomes added to pakistan_ncbi/"
