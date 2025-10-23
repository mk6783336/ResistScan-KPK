import pandas as pd
import numpy as np
from Bio import SeqIO
from pathlib import Path
from collections import Counter
import itertools

class KmerFeatureExtractor:
    def __init__(self, k=6):
        self.k = k
        self.kmer_vocab = self._generate_kmer_vocab()
    
    def _generate_kmer_vocab(self):
        """Generate all possible k-mers"""
        bases = ['A', 'C', 'G', 'T']
        return [''.join(p) for p in itertools.product(bases, repeat=self.k)]
    
    def extract_kmers(self, sequence):
        """Extract k-mer frequencies from sequence"""
        kmers = [sequence[i:i+self.k] for i in range(len(sequence)-self.k+1)]
        kmer_counts = Counter(kmers)
        
        # Create feature vector
        feature_vector = [kmer_counts.get(kmer, 0) for kmer in self.kmer_vocab]
        
        # Normalize
        total = sum(feature_vector)
        if total > 0:
            feature_vector = [x/total for x in feature_vector]
        
        return feature_vector
    
    def process_fasta(self, fasta_file):
        """Process FASTA file and extract k-mer features"""
        print(f"Processing {fasta_file}...")
        
        features = []
        genome_ids = []
        
        for record in SeqIO.parse(fasta_file, "fasta"):
            seq = str(record.seq).upper()
            kmer_features = self.extract_kmers(seq)
            features.append(kmer_features)
            genome_ids.append(record.id)
        
        return pd.DataFrame(features, columns=self.kmer_vocab, index=genome_ids)
    
    def process_all_genomes(self, genome_dir="data/raw/genomes"):
        """Process all genome files"""
        genome_dir = Path(genome_dir)
        fasta_files = list(genome_dir.glob("*.fna")) + list(genome_dir.glob("*.fasta"))
        
        print(f"Found {len(fasta_files)} genome files")
        
        all_features = []
        
        for fasta in fasta_files:
            features = self.process_fasta(fasta)
            all_features.append(features)
        
        if all_features:
            combined = pd.concat(all_features)
            output_path = Path("data/processed/genomic/kmer_features.csv")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            combined.to_csv(output_path)
            
            print(f"\n✅ Extracted k-mer features: {combined.shape}")
            return combined
        
        return None

if __name__ == "__main__":
    extractor = KmerFeatureExtractor(k=6)
    features = extractor.process_all_genomes()
