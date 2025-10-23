#!/bin/bash
set -e

echo "🌍 Downloading bacterial genomes from Pakistan (NCBI RefSeq)..."
echo "================================================================"

mkdir -p pakistan_ncbi

download_species() {
    local species="$1"
    local filename="$2"
    local count="$3"
    
    echo ""
    echo "📥 Downloading up to $count genomes of '$species' from Pakistan..."
    
    # Use Entrez-style advanced query (works in v18.9.0)
    datasets download genome taxon "$species" \
        --assembly-source refseq \
        --dehydrated \
        --filename "$filename" \
        --advanced-query "Pakistan[Location]" \
        --include genome
    
    if [ -f "$filename" ]; then
        unzip -o "$filename" -d "temp_$filename"
        find "temp_$filename" -name "*.fna" -exec mv {} pakistan_ncbi/ \; 2>/dev/null || true
        rm -rf "temp_$filename" "$filename"
        echo "✅ Moved .fna files to pakistan_ncbi/"
    else
        echo "⚠️  No genomes found for $species in Pakistan"
    fi
}

# Download
download_species "Escherichia coli" "ecoli.zip" 40
download_species "Klebsiella pneumoniae" "klebsiella.zip" 40
download_species "Salmonella enterica" "salmonella.zip" 40

total=$(ls pakistan_ncbi/*.fna 2>/dev/null | wc -l)
echo ""
echo "🎉 Total genomes downloaded: $total"
echo "📁 Saved in: data/raw/genomes/pakistan_ncbi/"
