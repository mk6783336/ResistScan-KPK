#!/bin/bash
set -e

mkdir -p pakistan_ncbi

download_species() {
    local species="$1"
    local name="$2"
    echo "📥 Downloading $species genomes (RefSeq)..."
    
    # Download as dehydrated package
    datasets download genome taxon "$species" \
        --assembly-source refseq \
        --dehydrated \
        --filename "${name}.zip"
    
    # Unzip and rehydrate
    unzip -o "${name}.zip" -d "${name}_pkg"
    datasets rehydrate --directory "${name}_pkg"
    
    # Move .fna files
    find "${name}_pkg" -name "*.fna" -exec mv {} pakistan_ncbi/ \; 2>/dev/null || true
    
    # Cleanup
    rm -rf "${name}.zip" "${name}_pkg"
    echo "✅ Done: $species"
}

# Download
download_species "Escherichia coli" "ecoli"
download_species "Klebsiella pneumoniae" "klebsiella"
download_species "Salmonella enterica" "salmonella"

# Final count
total=$(ls pakistan_ncbi/*.fna 2>/dev/null | wc -l)
echo "🎉 Total genomes downloaded: $total"
