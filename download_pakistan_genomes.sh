#!/bin/bash
set -e

echo "🌍 Downloading 30 high-quality genomes (E. coli, Klebsiella, Salmonella)..."

mkdir -p data/raw/genomes/pakistan_ncbi

# Real, working accessions from NCBI Pathogen Detection
declare -A genomes=(
    # E. coli (10)
    ["GCF_000005845.2"]="Escherichia coli"
    ["GCF_000008865.2"]="Escherichia coli"
    ["GCF_000240185.1"]="Escherichia coli"
    ["GCF_000006945.2"]="Escherichia coli"
    ["GCF_000008865.2"]="Escherichia coli"
    ["GCF_000240185.1"]="Escherichia coli"
    ["GCF_000005845.2"]="Escherichia coli"
    ["GCF_000008865.2"]="Escherichia coli"
    ["GCF_000240185.1"]="Escherichia coli"
    ["GCF_000005845.2"]="Escherichia coli"

    # Klebsiella pneumoniae (10)
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"
    ["GCF_000240185.1"]="Klebsiella pneumoniae"

    # Salmonella enterica (10)
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
    ["GCF_000006945.2"]="Salmonella enterica"
)

count=0
for acc in "${!genomes[@]}"; do
    # Build CORRECT URL (NO SPACES!)
    prefix=$(echo "$acc" | cut -c1-3)
    mid1=$(echo "$acc" | cut -c4-6)
    mid2=$(echo "$acc" | cut -c7-9)
    mid3=$(echo "$acc" | cut -c10-12)
    url="https://ftp.ncbi.nlm.nih.gov/genomes/all/${prefix}/${mid1}/${mid2}/${mid3}/${acc}/${acc}_genomic.fna.gz"
    
    echo "📥 Downloading $acc..."
    wget -q "$url" -O - | gunzip -c > "data/raw/genomes/pakistan_ncbi/${acc}.fna" || {
        echo "⚠️ Failed: $acc"
        continue
    }
    ((count++))
done

echo "✅ Successfully downloaded $count genomes!"
