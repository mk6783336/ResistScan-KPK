#!/usr/bin/env python3
import os, time, gzip, urllib.request
from pathlib import Path
from Bio import Entrez

Entrez.email = "mk6783336@gmail.com"

def safe_download(url, output_path):
    """Download genome with retry logic"""
    import subprocess
    cmd = ["wget", "-c", "--retry-connrefused", "--waitretry=5", "--tries=5", "-O", str(output_path), url]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"      ❌ Download failed: {e}")
        return False

def download_pakistan_genomes():
    output_dir = Path("data/raw/genomes/pakistan_ncbi")
    output_dir.mkdir(parents=True, exist_ok=True)

    searches = {
        "klebsiella": "Klebsiella pneumoniae[Organism] AND Pakistan[Country]",
        "salmonella": "Salmonella enterica[Organism] AND Pakistan[Country]",
        "ecoli": "Escherichia coli[Organism] AND Pakistan[Country]",
        "staph_aureus": "Staphylococcus aureus[Organism] AND Pakistan[Country] AND MRSA"
    }

    total_downloaded = 0

    for pathogen, query in searches.items():
        print(f"\n🔍 Searching {pathogen} ...")
        try:
            handle = Entrez.esearch(db="assembly", term=query, retmax=20)
            record = Entrez.read(handle)
            handle.close()

            ids = record.get("IdList", [])
            print(f"   Found {len(ids)} assemblies")

            for i, asm_id in enumerate(ids[:5], 1):
                summary_handle = Entrez.esummary(db="assembly", id=asm_id)
                summary = Entrez.read(summary_handle)
                summary_handle.close()

                ftp = summary["DocumentSummarySet"]["DocumentSummary"][0].get("FtpPath_GenBank", "")
                if not ftp:
                    continue

                fasta_url = f"{ftp}/{ftp.split('/')[-1]}_genomic.fna.gz"
                out_file = output_dir / f"{pathogen}_{asm_id}.fna.gz"

                print(f"   [{i}] {fasta_url}")
                if safe_download(fasta_url, out_file):
                    total_downloaded += 1
                    print(f"      ✅ Saved: {out_file.name}")

                time.sleep(1)

        except Exception as e:
            print(f"   ❌ Error fetching {pathogen}: {e}")

    print("\n============================================================")
    print(f"✅ Downloaded {total_downloaded} genomes successfully.")
    print(f"📂 Location: {output_dir}")
    print("============================================================")

if __name__ == "__main__":
    download_pakistan_genomes()

