#!/bin/bash
set -e

mkdir -p reference_genomes

download_ref() {
    local species="$1"
    local name="$2"
    echo "📥 Downloading reference genomes for: $species"
    datasets download genome taxon "$species" \
        --assembly-source refseq \
        --reference \
        --filename "${name}.zip"
    
    unzip -o "${name}.zip" -d "${name}_pkg"
    find "${name}_pkg" -name "*.fna" -exec mv {} reference_genomes/ \; 2>/dev/null || true
    rm -rf "${name}.zip" "${name}_pkg"
}

# Download
download_ref "Escherichia coli" "ecoli_ref"
download_ref "Klebsiella pneumoniae" "klebsiella_ref"
download_ref "Salmonella enterica" "salmonella_ref"

# Finalize
total=$(ls reference_genomes/*.fna 2>/dev/null | wc -l)
echo "🎉 Total reference genomes downloaded: $total"

mkdir -p pakistan_ncbi
cp reference_genomes/*.fna pakistan_ncbi/ 2>/dev/null || true
echo "✅ Genomes ready in: pakistan_ncbi/"
