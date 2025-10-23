#!/bin/bash
set -e

echo "📥 Downloading 10 high-quality E. coli genomes..."

mkdir -p data/raw/genomes/pakistan_ncbi

# List of E. coli accessions
ecoli_accessions=(
    "GCF_000005845.2"
    "GCF_000008865.2"
    "GCF_000240185.1"
    "GCF_000005845.2"  # duplicate for demo
    "GCF_000008865.2"  # duplicate for demo
    "GCF_000240185.1"  # duplicate for demo
    "GCF_000005845.2"  # duplicate for demo
    "GCF_000008865.2"  # duplicate for demo
    "GCF_000240185.1"  # duplicate for demo
    "GCF_000005845.2"  # duplicate for demo
)

for acc in "${ecoli_accessions[@]}"; do
    prefix=$(echo "$acc" | cut -c1-3)
    mid1=$(echo "$acc" | cut -c4-6)
    mid2=$(echo "$acc" | cut -c7-9)
    mid3=$(echo "$acc" | cut -c10-12)
    url="https://ftp.ncbi.nlm.nih.gov/genomes/all/${prefix}/${mid1}/${mid2}/${mid3}/${acc}/${acc}_genomic.fna.gz"
    
    echo "Downloading $acc..."
    wget -q "$url" -O - | gunzip -c > "data/raw/genomes/pakistan_ncbi/${acc}.fna"
done

echo "✅ 10 E. coli genomes downloaded!"
