#!/bin/bash

echo "🔥 RESISTSCAN-KPK: REAL GENOME RETRAINING"
echo "=========================================="

cd ~/ResistScan-KPK

# Count genomes
GENOME_COUNT=$(ls data/raw/genomes/pakistan_ncbi/*.fna 2>/dev/null | wc -l)

echo "📊 Found: $GENOME_COUNT genome files"

if [ $GENOME_COUNT -eq 0 ]; then
    echo "❌ No .fna files found!"
    echo "Converting .fasta to .fna..."
    
    cd data/raw/genomes/pakistan_ncbi
    
    # Decompress .fasta.gz
    for file in *.fasta.gz; do
        gunzip -f "$file" 2>/dev/null
    done
    
    # Rename .fasta to .fna
    for file in *.fasta; do
        [ -f "$file" ] && mv "$file" "${file%.fasta}.fna"
    done
    
    cd ~/ResistScan-KPK
    
    GENOME_COUNT=$(ls data/raw/genomes/pakistan_ncbi/*.fna 2>/dev/null | wc -l)
    echo "✅ Now have: $GENOME_COUNT .fna files"
fi

if [ $GENOME_COUNT -lt 5 ]; then
    echo "❌ Need at least 5 genomes. Only have $GENOME_COUNT"
    exit 1
fi

# Combine genomes
echo ""
echo "🔗 Combining genomes..."
cat data/raw/genomes/pakistan_ncbi/*.fna > data/processed/genomic/pakistan_combined.fna

SIZE=$(du -h data/processed/genomic/pakistan_combined.fna | cut -f1)
echo "✅ Combined: $SIZE"

# Extract metadata
echo ""
echo "📊 Extracting metadata..."

python << 'PYEND'
from Bio import SeqIO
from pathlib import Path
import pandas as pd

genome_dir = Path("data/raw/genomes/pakistan_ncbi")
records = []

for fna in genome_dir.glob("*.fna"):
    fname = fna.name.lower()
    
    if "klebsiella" in fname:
        species = "Klebsiella pneumoniae"
    elif "salmonella" in fname:
        species = "Salmonella enterica"
    else:
        species = "Unknown"
    
    for record in SeqIO.parse(fna, "fasta"):
        seq = str(record.seq).upper()
        
        if len(seq) < 1000:
            continue
        
        gc = 100 * (seq.count("G") + seq.count("C")) / len(seq)
        
        records.append({
            "file": fna.name,
            "species": species,
            "genome_id": record.id,
            "length_bp": len(seq),
            "gc_content": round(gc, 2)
        })

df = pd.DataFrame(records)
df.to_csv("data/processed/genomic/genome_metadata.csv", index=False)

print(f"✅ Metadata: {len(df)} sequences")
print(f"\nSpecies distribution:")
print(df['species'].value_counts())
PYEND

# Retrain CNN
echo ""
echo "🧠 Retraining CNN..."

python << 'PYCNN'
import sys
sys.path.append('src')
from pathlib import Path
import numpy as np
from Bio import SeqIO
from collections import Counter
import pandas as pd

print("\n🧬 CNN RETRAINING PIPELINE")
print("="*60)

# Load genomes
genome_file = Path("data/processed/genomic/pakistan_combined.fna")

sequences = []
labels = []

for record in SeqIO.parse(genome_file, "fasta"):
    seq = str(record.seq).upper()
    
    if len(seq) < 1000:
        continue
    
    # Label from sequence ID
    rec_id = record.id.lower()
    
    if 'klebsiella' in rec_id or 'kpn' in rec_id:
        label = 'klebsiella_resistant'
    elif 'salmonella' in rec_id or 'sal' in rec_id:
        label = 'salmonella_resistant'
    else:
        label = 'multidrug_resistant'
    
    sequences.append(seq)
    labels.append(label)

print(f"✅ Loaded {len(sequences)} sequences")
print(f"\nLabels:")
for label, count in Counter(labels).items():
    print(f"  {label}: {count}")

if len(sequences) < 5:
    print("\n❌ Need at least 5 sequences!")
    sys.exit(1)

# Import CNN
from genomics.genomic_deep_learning import GenomicCNN
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
import joblib
import json

# Encode
label_encoder = LabelEncoder()
y = label_encoder.fit_transform(labels)

# Initialize trainer
trainer = GenomicCNN(k=6)
trainer.generate_all_kmers()
vocab_size = len(trainer.kmer_to_idx)

print(f"\n🔤 K-mer vocabulary: {vocab_size:,}")

# Convert to vectors
X = np.array([trainer.kmer_vector(seq) for seq in sequences])
print(f"Feature matrix: {X.shape}")

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\nTrain: {len(X_train)} | Test: {len(X_test)}")

# Build & train
model = trainer.build_model(vocab_size, len(label_encoder.classes_))

print("\n🚀 Training...")

from tensorflow.keras.callbacks import EarlyStopping

history = model.fit(
    X_train, y_train,
    validation_data=(X_test, y_test),
    epochs=30,
    batch_size=16,
    callbacks=[EarlyStopping(patience=10, restore_best_weights=True)],
    verbose=1
)

# Evaluate
results = model.evaluate(X_test, y_test, verbose=0)

print(f"\n{'='*60}")
print(f"✅ TRAINING COMPLETE!")
print(f"Test Accuracy: {results[1]*100:.2f}%")
print(f"{'='*60}")

# Save
output_dir = Path("models/genomic")
output_dir.mkdir(parents=True, exist_ok=True)

model.save(output_dir / "genomic_cnn_pakistan.h5")
joblib.dump(label_encoder, output_dir / "label_encoder_pakistan.pkl")
joblib.dump(trainer.kmer_to_idx, output_dir / "kmer_vocab_pakistan.pkl")

metadata = {
    'k': 6,
    'vocab_size': vocab_size,
    'classes': list(label_encoder.classes_),
    'test_accuracy': float(results[1]),
    'num_genomes': len(sequences)
}

with open(output_dir / "metadata_pakistan.json", 'w') as f:
    json.dump(metadata, f, indent=2)

print("\n💾 Models saved to models/genomic/")
PYCNN

echo ""
echo "✅✅✅ COMPLETE! ✅✅✅"
echo ""
echo "Run dashboard: streamlit run app/final_dashboard.py"
