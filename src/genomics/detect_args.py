import subprocess
import pandas as pd
from pathlib import Path

class ARGDetector:
    def __init__(self, genome_dir="data/raw/genomes"):
        self.genome_dir = Path(genome_dir)
        self.output_dir = Path("data/processed/genomic")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def run_abricate(self, fasta_file):
        """Run ABRicate on a genome file"""
        output_file = self.output_dir / f"{fasta_file.stem}_abricate.tsv"
        
        cmd = [
            "abricate",
            "--db", "card",  # CARD database
            str(fasta_file),
            ">", str(output_file)
        ]
        
        try:
            subprocess.run(" ".join(cmd), shell=True, check=True)
            return pd.read_csv(output_file, sep='\t')
        except Exception as e:
            print(f"Error running ABRicate on {fasta_file}: {e}")
            return None
    
    def process_all_genomes(self):
        """Process all FASTA files in genome directory"""
        fasta_files = list(self.genome_dir.glob("*.fna")) + \
                     list(self.genome_dir.glob("*.fasta"))
        
        print(f"Found {len(fasta_files)} genome files")
        
        all_results = []
        
        for fasta in fasta_files:
            print(f"Processing {fasta.name}...")
            result = self.run_abricate(fasta)
            if result is not None:
                result['genome_id'] = fasta.stem
                all_results.append(result)
        
        if all_results:
            combined = pd.concat(all_results, ignore_index=True)
            combined.to_csv(self.output_dir / "all_arg_detections.csv", index=False)
            print(f"\n✅ Detected {len(combined)} resistance genes")
            return combined
        
        return None

if __name__ == "__main__":
    detector = ARGDetector()
    results = detector.process_all_genomes()
    
    if results is not None:
        print("\n📊 Gene Summary:")
        print(results['GENE'].value_counts().head(10))
