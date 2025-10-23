#!/usr/bin/env python3
import os, subprocess, shutil, json, pandas as pd
from pathlib import Path

GENOME_DIR = Path("data/raw/genomes/pakistan_ncbi")
OUT_DIR = Path("data/processed/genomic")
AMR_CSV = OUT_DIR / "amr_annotations.csv"
METADATA_JSON = OUT_DIR / "amr_metadata.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def get_organism(filename):
    n = filename.lower()
    if "ecoli" in n or "gca" in n or "gcf" in n: return "Escherichia"
    if "salmonella" in n: return "Salmonella"
    if "klebsiella" in n: return "Klebsiella_pneumoniae"
    return "Escherichia"

AMRFINDER_PATH = shutil.which("amrfinder")
if not AMRFINDER_PATH:
    raise SystemExit("❌ AMRFinderPlus not found. Install via conda.")

print(f"✅ AMRFinderPlus found at: {AMRFINDER_PATH}")

fna_files = list(GENOME_DIR.glob("*.fna"))
if not fna_files:
    raise SystemExit("❌ No .fna files found.")

print(f"🧬 Found {len(fna_files)} genomes for AMR analysis.")
records = []

for fna_file in sorted(fna_files):
    print(f"🔹 Processing {fna_file.name} ...")
    organism = get_organism(fna_file.name)
    tmp_out = OUT_DIR / f"{fna_file.stem}_amr.tsv"
    
    cmd = [AMRFINDER_PATH, "-n", str(fna_file), "--organism", organism, "--plus", "--output", str(tmp_out)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"⚠️ Warning: AMRFinder failed on {fna_file.name}")
        continue

    if tmp_out.exists() and tmp_out.stat().st_size > 0:
        try:
            df = pd.read_csv(tmp_out, sep="\t", comment="#")
            for _, row in df.iterrows():
                records.append({
                    "sequence_name": fna_file.stem,
                    "gene_symbol": row.get("Element symbol", "N/A"),
                    "resistance_class": row.get("Class", "N/A"),
                    "organism": organism
                })
        except Exception as e:
            print(f"⚠️ Parse error for {fna_file.name}: {e}")
        tmp_out.unlink(missing_ok=True)
    else:
        tmp_out.unlink(missing_ok=True)

if records:
    df = pd.DataFrame(records)
    df.to_csv(AMR_CSV, index=False)
    print(f"\n✅ AMR annotations saved → {AMR_CSV}")
    print(f"🧩 Total genes detected: {len(df)}")
else:
    print("⚠️ No resistance genes detected.")

metadata = {
    "total_genomes": len(fna_files),
    "total_genes_detected": len(records),
    "amrfinder_version": subprocess.check_output([AMRFINDER_PATH, "--version"], text=True).strip(),
    "database_version": "2025-07-16.1",
    "mode": "AMRFinderPlus"
}
with open(METADATA_JSON, "w") as f:
    json.dump(metadata, f, indent=2)
print(f"\n💾 Metadata saved → {METADATA_JSON}")
print("\n✅✅✅ ResistScan-KPK — AMR Integration Complete ✅✅✅")
