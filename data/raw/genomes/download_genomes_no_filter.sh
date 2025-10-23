#!/bin/bash
set -e

echo "🌍 Downloading RefSeq genomes (no country filter)..."
mkdir -p pakistan_ncbi_temp

download_all() {
    local species="$1"
    local filename="$2"
    
    echo "📥 Downloading $species genomes (RefSeq)..."
    datasets download genome taxon "$species" \
        --assembly-source refseq \
        --dehydrated \
        --filename "$filename" \
        --include genome
    
    if [ -f "$filename" ]; then
        unzip -o "$filename" -d "temp_$filename"
        find "temp_$filename" -name "*.fna" -exec mv {} pakistan_ncbi_temp/ \; 2>/dev/null || true
        rm -rf "temp_$filename" "$filename"
        echo "✅ Moved .fna files"
    fi
}

# Download
download_all "Escherichia coli" "ecoli.zip"
download_all "Klebsiella pneumoniae" "klebsiella.zip"
download_all "Salmonella enterica" "salmonella.zip"

echo "🔍 Total genomes: $(ls pakistan_ncbi_temp/*.fna 2>/dev/null | wc -l)"
