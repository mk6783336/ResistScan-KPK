#!/bin/bash
set -e

mkdir -p ~/ResistScan-KPK/data/raw/genomes/pakistan_ncbi
cd ~/ResistScan-KPK/data/raw/genomes/pakistan_ncbi

echo "🌍 Fetching Pakistani bacterial genome accessions..."

# Define species and search terms
declare -A species_terms=(
    ["Escherichia coli"]="Escherichia coli[Organism]"
    ["Klebsiella pneumoniae"]="Klebsiella pneumoniae[Organism]"
    ["Salmonella enterica"]="Salmonella enterica[Organism]"
)

total=0

for species in "${!species_terms[@]}"; do
    echo "🔍 Searching for $species from Pakistan..."
    
    # Get assembly accessions (RefSeq, complete or scaffold, from Pakistan)
    esearch -db assembly -query "${species_terms[$species]} AND Pakistan[Country] AND refseq[filter]" | \
    esummary | \
    xtract -pattern DocumentSummary -element FtpPath_RefSeq | \
    awk -F"/" '{print $NF}' > "${species// /_}.accessions.txt"

    count=$(wc -l < "${species// /_}.accessions.txt")
    echo "   Found $count assemblies for $species"

    # Download .fna.gz files
    while read -r acc; do
        if [ -n "$acc" ]; then
            url="https://ftp.ncbi.nlm.nih.gov/genomes/all/$(echo $acc | sed 's/./&\//4; s/./&\//7; s/./&\//10; s/./&\//13')"
            full_url="$url/${acc}/${acc}_genomic.fna.gz"
            wget -q "$full_url" -O "${acc}.fna.gz"
            gunzip -f "${acc}.fna.gz"
            ((total++))
        fi
    done < "${species// /_}.accessions.txt"
done

echo ""
echo "🎉 Total genomes downloaded: $total"
echo "📁 Saved in: ~/ResistScan-KPK/data/raw/genomes/pakistan_ncbi/"
