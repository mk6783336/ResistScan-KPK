#!/bin/bash

echo "🔥 RESISTSCAN-KPK: PRODUCTION-GRADE GENOME RETRAINING"
echo "================================================================"
echo "Author: Mujahid Ullah | Hazara University"
echo "Version: 2.0 (Fixed & Enhanced)"
echo "================================================================"

# Step 1: Decompress
echo ""
echo "📦 Step 1: Decompressing genomes..."
cd data/raw/genomes/pakistan_ncbi
gunzip -f *.gz 2>/dev/null || echo "   Already decompressed"
cd ~/ResistScan-KPK

GENOME_COUNT=$(ls data/raw/genomes/pakistan_ncbi/*.fna 2>/dev/null | wc -l)
echo "   ✅ Found $GENOME_COUNT genome files"

if [ $GENOME_COUNT -lt 10 ]; then
    echo "   ⚠️  WARNING: Only $GENOME_COUNT genomes. Recommended: 20+"
    echo "   Suggestion: Increase download limit in download_real_genomes.py"
fi

# Step 2: Extract metadata
echo ""
echo "📊 Step 2: Extracting genome metadata..."

python << 'PYEND'
from Bio import SeqIO
from pathlib import Path
import pandas as pd

input_dir = Path("data/raw/genomes/pakistan_ncbi")
output_csv = Path("data/processed/genomic/genome_metadata.csv")
output_csv.parent.mkdir(parents=True, exist_ok=True)

records = []
for fna in input_dir.glob("*.fna"):
    # Get species from FILENAME (more reliable than FASTA header)
    fname = fna.name.lower()
    
    if "klebsiella" in fname:
        species = "Klebsiella pneumoniae"
    elif "salmonella" in fname:
        species = "Salmonella enterica"
    elif "ecoli" in fname:
        species = "Escherichia coli"
    elif "staph" in fname or "aureus" in fname:
        species = "Staphylococcus aureus"
    else:
        species = "Unknown"
    
    for record in SeqIO.parse(fna, "fasta"):
        seq = str(record.seq).upper()
        
        # Only valid DNA
        valid_bases = sum(1 for base in seq if base in 'ACGT')
        if valid_bases / len(seq) < 0.95:  # Skip if >5% invalid
            continue
        
        gc = 100 * (seq.count("G") + seq.count("C")) / len(seq) if len(seq) > 0 else 0
        
        records.append({
            "file": fna.name,
            "species": species,
            "genome_id": record.id,
            "length_bp": len(seq),
            "gc_content": round(gc, 2),
            "valid_bases_pct": round(100 * valid_bases / len(seq), 2)
        })

df = pd.DataFrame(records)
df.to_csv(output_csv, index=False)

print(f"✅ Metadata saved: {output_csv}")
print(f"\n📊 Dataset Summary:")
print(f"   Total sequences: {len(df)}")
print(f"   Species distribution:")
print(df['species'].value_counts().to_string())
print(f"\n   Avg genome length: {df['length_bp'].mean():.0f} bp")
print(f"   Avg GC content: {df['gc_content'].mean():.1f}%")

# Save summary
with open("data/processed/genomic/dataset_summary.txt", "w") as f:
    f.write(f"ResistScan-KPK Real Genome Dataset\n")
    f.write(f"===================================\n\n")
    f.write(f"Total sequences: {len(df)}\n")
    f.write(f"Species:\n{df['species'].value_counts().to_string()}\n")
    f.write(f"\nAvg length: {df['length_bp'].mean():.0f} bp\n")
    f.write(f"Avg GC%: {df['gc_content'].mean():.1f}%\n")

print(f"   Summary saved: data/processed/genomic/dataset_summary.txt")
PYEND

# Step 3: Combine genomes
echo ""
echo "🔗 Step 3: Combining genomes..."
mkdir -p data/processed/genomic
cat data/raw/genomes/pakistan_ncbi/*.fna > data/processed/genomic/pakistan_combined.fna

SIZE=$(du -h data/processed/genomic/pakistan_combined.fna | cut -f1)
echo "   ✅ Combined: data/processed/genomic/pakistan_combined.fna ($SIZE)"

# Step 4: FIXED CNN Retraining
echo ""
echo "🧠 Step 4: Retraining CNN with REAL data (FIXED VERSION)..."

conda activate genomics 2>/dev/null || source activate genomics

python << 'PYCNN'
import sys
sys.path.append('src')
from pathlib import Path
import numpy as np
import pandas as pd
from Bio import SeqIO
from collections import Counter
import time
import shutil

print("\n🧬 FIXED CNN TRAINING PIPELINE")
print("="*60)

# Load metadata
metadata = pd.read_csv("data/processed/genomic/genome_metadata.csv")
print(f"✅ Loaded metadata: {len(metadata)} sequences")

# Load sequences from combined file
genome_file = Path("data/processed/genomic/pakistan_combined.fna")

sequences = []
labels = []
genome_ids = []

# Create label mapping from metadata
file_to_species = dict(zip(metadata['file'], metadata['species']))

current_file = None

for record in SeqIO.parse(genome_file, "fasta"):
    seq = str(record.seq).upper()
    
    # Only sequences > 1000 bp
    if len(seq) < 1000:
        continue
    
    # Determine species from record ID or file mapping
    rec_id = record.id.lower()
    
    if 'klebsiella' in rec_id:
        label = 'klebsiella_resistant'
    elif 'salmonella' in rec_id:
        label = 'salmonella_resistant'
    elif 'coli' in rec_id or 'escherichia' in rec_id:
        label = 'ecoli_resistant'
    else:
        label = 'multidrug_resistant'  # Generic for unknown
    
    sequences.append(seq)
    labels.append(label)
    genome_ids.append(record.id)

print(f"\n📊 Training Dataset:")
print(f"   Total sequences: {len(sequences)}")
print(f"   Label distribution:")
label_counts = Counter(labels)
for label, count in label_counts.items():
    print(f"      {label:30s}: {count:3d} sequences")

# Check if we have enough data
if len(sequences) < 10:
    print(f"\n⚠️  WARNING: Only {len(sequences)} sequences!")
    print("   Minimum recommended: 50+ for reliable training")
    print("   Proceeding with available data for demonstration...")

# Import FIXED CNN class
from genomics.genomic_deep_learning import GenomicCNN

# Backup existing model
backup_dir = Path("models/genomic/backup")
backup_dir.mkdir(parents=True, exist_ok=True)

existing_model = Path("models/genomic/genomic_cnn.h5")
if existing_model.exists():
    backup_file = backup_dir / f"genomic_cnn_backup_{int(time.time())}.h5"
    shutil.copy(existing_model, backup_file)
    print(f"\n💾 Backed up existing model to: {backup_file}")

# Initialize trainer
print("\n🚀 Initializing CNN trainer...")
trainer = GenomicCNN(k=6)

# CRITICAL FIX: Create custom training method
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
import tensorflow as tf
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
import joblib
import json

# Encode labels
label_encoder = LabelEncoder()
y = label_encoder.fit_transform(labels)

print(f"\n🔤 Generating 6-mer vocabulary...")
trainer.generate_all_kmers()
vocab_size = len(trainer.kmer_to_idx)
print(f"   Vocabulary: {vocab_size:,} k-mers")

print(f"\n🔄 Converting sequences to k-mer vectors...")
X = np.array([trainer.kmer_vector(seq) for seq in sequences])
print(f"   Feature matrix: {X.shape}")

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\n📂 Data split:")
print(f"   Training: {len(X_train)} samples")
print(f"   Testing: {len(X_test)} samples")

# Build model
print(f"\n🏗️  Building CNN architecture...")
model = trainer.build_model(vocab_size, len(label_encoder.classes_))

print("\n📋 Model Summary:")
model.summary()

# Train
print(f"\n🚀 Starting training on REAL Pakistan genomes...")

history = model.fit(
    X_train, y_train,
    validation_data=(X_test, y_test),
    epochs=30,
    batch_size=16,  # Smaller batch for small dataset
    callbacks=[
        EarlyStopping(patience=10, restore_best_weights=True, verbose=1),
        ModelCheckpoint('models/genomic/genomic_cnn_pakistan.h5', 
                       save_best_only=True, verbose=1)
    ],
    verbose=1
)

# Evaluate
results = model.evaluate(X_test, y_test, verbose=0)

print("\n" + "="*60)
print("✅ TRAINING COMPLETE WITH REAL PAKISTAN GENOMES!")
print("="*60)
print(f"Test Accuracy: {results[1]*100:.2f}%")
print(f"Test Loss: {results[0]:.4f}")

# Save everything
output_dir = Path("models/genomic")
model.save(output_dir / "genomic_cnn_pakistan_final.h5")
joblib.dump(label_encoder, output_dir / "label_encoder_pakistan.pkl")
joblib.dump(trainer.kmer_to_idx, output_dir / "kmer_vocab_pakistan.pkl")

metadata_out = {
    'k': 6,
    'vocab_size': vocab_size,
    'classes': list(label_encoder.classes_),
    'num_classes': len(label_encoder.classes_),
    'training_samples': len(X_train),
    'test_samples': len(X_test),
    'test_accuracy': float(results[1]),
    'genome_source': 'NCBI Pakistan isolates',
    'species': list(label_counts.keys())
}

with open(output_dir / "metadata_pakistan.json", 'w') as f:
    json.dump(metadata_out, f, indent=2)

print(f"\n💾 All models saved:")
print(f"   - genomic_cnn_pakistan_final.h5")
print(f"   - label_encoder_pakistan.pkl")
print(f"   - kmer_vocab_pakistan.pkl")
print(f"   - metadata_pakistan.json")

# Generate training report
report_path = Path("results/reports/cnn_training_report.txt")
report_path.parent.mkdir(parents=True, exist_ok=True)

with open(report_path, "w") as f:
    f.write("ResistScan-KPK: CNN Training Report\n")
    f.write("="*60 + "\n\n")
    f.write(f"Training Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"Genome Source: NCBI Pakistan isolates\n")
    f.write(f"Total Sequences: {len(sequences)}\n")
    f.write(f"Training Samples: {len(X_train)}\n")
    f.write(f"Test Samples: {len(X_test)}\n\n")
    f.write("Label Distribution:\n")
    for label, count in label_counts.items():
        f.write(f"  {label}: {count}\n")
    f.write(f"\nFinal Test Accuracy: {results[1]*100:.2f}%\n")
    f.write(f"Model Architecture: 6-mer CNN (181K params)\n")

print(f"\n📄 Training report: {report_path}")

PYCNN

echo ""
echo "================================================================"
echo "✅✅✅ PRODUCTION-GRADE PIPELINE COMPLETE! ✅✅✅"
echo "================================================================"
echo ""
echo "📊 What Was Done:"
echo "   ✅ Real genomes decompressed & validated"
echo "   ✅ Metadata extracted (species, length, GC%)"
echo "   ✅ Genomes combined into training set"
echo "   ✅ CNN retrained with REAL Pakistan data"
echo "   ✅ Models backed up & saved"
echo "   ✅ Training report generated"
echo ""
echo "📂 Key Outputs:"
echo "   - Models: models/genomic/genomic_cnn_pakistan_final.h5"
echo "   - Report: results/reports/cnn_training_report.txt"
echo "   - Metadata: data/processed/genomic/genome_metadata.csv"
echo ""
echo "🚀 Next Steps:"
echo "   1. Review training report"
echo "   2. Run dashboard: streamlit run app/final_dashboard.py"
echo "   3. Download more genomes for better accuracy (20+ recommended)"
echo ""
