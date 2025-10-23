"""
ResistScan-KPK: Deep Learning CNN for AMR Gene Prediction
Uses k-mer features from genomic sequences
"""

import numpy as np
import pandas as pd
from pathlib import Path
from Bio import SeqIO
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import joblib
import json

class GenomicCNNTrainer:
    def __init__(self, k=6):
        self.k = k  # k-mer size
        self.model = None
        self.label_encoder = None
        self.kmer_to_idx = None
        
    def sequence_to_kmers(self, sequence, k=6):
        """Extract k-mers from DNA sequence"""
        kmers = []
        for i in range(len(sequence) - k + 1):
            kmer = sequence[i:i+k]
            if set(kmer).issubset({'A', 'T', 'G', 'C'}):  # Valid DNA
                kmers.append(kmer)
        return kmers
    
    def create_kmer_vocabulary(self, sequences):
        """Build k-mer vocabulary from all sequences"""
        all_kmers = set()
        for seq in sequences:
            kmers = self.sequence_to_kmers(seq, self.k)
            all_kmers.update(kmers)
        
        # Create kmer to index mapping
        self.kmer_to_idx = {kmer: idx for idx, kmer in enumerate(sorted(all_kmers))}
        return self.kmer_to_idx
    
    def sequence_to_vector(self, sequence, vocab_size):
        """Convert sequence to k-mer frequency vector"""
        vector = np.zeros(vocab_size)
        kmers = self.sequence_to_kmers(sequence, self.k)
        
        for kmer in kmers:
            if kmer in self.kmer_to_idx:
                vector[self.kmer_to_idx[kmer]] += 1
        
        # Normalize
        if vector.sum() > 0:
            vector = vector / vector.sum()
        
        return vector
    
    def load_genome_sequences(self):
        """Load FASTA genome file"""
        genome_file = Path("data/raw/genomes/GCA_004357225.1.fasta")
        
        if not genome_file.exists():
            print(f"❌ Genome file not found: {genome_file}")
            return None, None
        
        print(f"📂 Loading genome: {genome_file.name}")
        
        sequences = []
        labels = []
        
        # Load sequences
        for record in SeqIO.parse(genome_file, "fasta"):
            seq = str(record.seq).upper()
            sequences.append(seq)
            
            # Simple label based on sequence length (placeholder)
            # In real scenario, use actual AMR phenotype labels
            label = "resistant" if len(seq) > 5000 else "sensitive"
            labels.append(label)
        
        print(f"✅ Loaded {len(sequences)} sequences")
        return sequences, labels
    
    def load_amr_gene_data(self):
        """Load AMR gene data and create training examples"""
        try:
            amr_data = pd.read_csv("data/processed/genomic/amr_genes_extracted.csv")
            
            # Group by gene and create synthetic sequences
            # In production, you'd use actual gene sequences
            gene_groups = amr_data.groupby('Gene')
            
            sequences = []
            labels = []
            
            for gene, group in gene_groups:
                # Create synthetic sequence based on gene name (for demo)
                # In production, extract actual sequences from genome
                seq_length = np.random.randint(300, 1500)
                synthetic_seq = ''.join(np.random.choice(['A', 'T', 'G', 'C'], seq_length))
                
                sequences.append(synthetic_seq)
                
                # Label based on gene resistance class
                if any(x in gene.lower() for x in ['bla', 'ctx', 'tem', 'oxa']):
                    labels.append('beta_lactam')
                elif any(x in gene.lower() for x in ['tet', 'doxy']):
                    labels.append('tetracycline')
                elif any(x in gene.lower() for x in ['sul', 'tmp']):
                    labels.append('sulfonamide')
                elif any(x in gene.lower() for x in ['qnr', 'gyr', 'par']):
                    labels.append('quinolone')
                else:
                    labels.append('other')
            
            print(f"✅ Created {len(sequences)} gene-based examples")
            print(f"   Label distribution: {pd.Series(labels).value_counts().to_dict()}")
            
            return sequences, labels
            
        except FileNotFoundError:
            print("⚠️ AMR gene data not found, using genome sequences")
            return self.load_genome_sequences()
    
    def build_cnn_model(self, input_dim, num_classes):
        """Build 1D CNN for k-mer classification"""
        model = keras.Sequential([
            layers.Input(shape=(input_dim,)),
            layers.Reshape((input_dim, 1)),
            
            # Conv Block 1
            layers.Conv1D(64, kernel_size=3, activation='relu', padding='same'),
            layers.MaxPooling1D(pool_size=2),
            layers.Dropout(0.3),
            
            # Conv Block 2
            layers.Conv1D(128, kernel_size=3, activation='relu', padding='same'),
            layers.MaxPooling1D(pool_size=2),
            layers.Dropout(0.3),
            
            # Conv Block 3
            layers.Conv1D(256, kernel_size=3, activation='relu', padding='same'),
            layers.GlobalMaxPooling1D(),
            
            # Dense layers
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.3),
            
            # Output
            layers.Dense(num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def train(self):
        """Main training pipeline"""
        print("\n" + "="*70)
        print("🧬 ResistScan-KPK: Deep Learning CNN Training")
        print("="*70)
        
        # Load data
        sequences, labels = self.load_amr_gene_data()
        
        if not sequences:
            print("❌ No sequences loaded!")
            return None
        
        # Encode labels
        self.label_encoder = LabelEncoder()
        y = self.label_encoder.fit_transform(labels)
        
        print(f"\n📊 Dataset:")
        print(f"   Sequences: {len(sequences)}")
        print(f"   Classes: {len(self.label_encoder.classes_)}")
        print(f"   Classes: {list(self.label_encoder.classes_)}")
        
        # Create k-mer vocabulary
        print(f"\n🔤 Building {self.k}-mer vocabulary...")
        self.create_kmer_vocabulary(sequences)
        vocab_size = len(self.kmer_to_idx)
        print(f"   Vocabulary size: {vocab_size:,} unique {self.k}-mers")
        
        # Convert sequences to k-mer vectors
        print(f"\n🔄 Converting sequences to k-mer vectors...")
        X = np.array([self.sequence_to_vector(seq, vocab_size) for seq in sequences])
        print(f"   Feature matrix: {X.shape}")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"\n📂 Data split:")
        print(f"   Training: {len(X_train)} samples")
        print(f"   Testing: {len(X_test)} samples")
        
        # Build model
        print(f"\n🏗️ Building CNN model...")
        self.model = self.build_cnn_model(vocab_size, len(self.label_encoder.classes_))
        
        print(f"\n📋 Model Architecture:")
        self.model.summary()
        
        # Train
        print(f"\n🚀 Training model...")
        
        history = self.model.fit(
            X_train, y_train,
            validation_data=(X_test, y_test),
            epochs=50,
            batch_size=32,
            verbose=1,
            callbacks=[
                keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
                keras.callbacks.ReduceLROnPlateau(factor=0.5, patience=5)
            ]
        )
        
        # Evaluate
        print(f"\n📊 Evaluation:")
        test_loss, test_acc = self.model.evaluate(X_test, y_test, verbose=0)
        print(f"   Test Accuracy: {test_acc*100:.2f}%")
        print(f"   Test Loss: {test_loss:.4f}")
        
        # Save
        self.save_model()
        
        return history
    
    def save_model(self):
        """Save model and encoders"""
        output_dir = Path("models/genomic")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save Keras model
        self.model.save(output_dir / "cnn_amr_model.h5")
        
        # Save encoders and vocabulary
        joblib.dump(self.label_encoder, output_dir / "label_encoder.pkl")
        joblib.dump(self.kmer_to_idx, output_dir / "kmer_vocabulary.pkl")
        
        # Save metadata
        metadata = {
            'k': self.k,
            'vocab_size': len(self.kmer_to_idx),
            'classes': list(self.label_encoder.classes_),
            'num_classes': len(self.label_encoder.classes_)
        }
        
        with open(output_dir / "model_metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"\n✅ Model saved to: {output_dir}")
        print(f"   - cnn_amr_model.h5")
        print(f"   - label_encoder.pkl")
        print(f"   - kmer_vocabulary.pkl")
        print(f"   - model_metadata.json")

if __name__ == "__main__":
    trainer = GenomicCNNTrainer(k=6)
    history = trainer.train()
    
    if history:
        print("\n" + "="*70)
        print("✅ TRAINING COMPLETE!")
        print("="*70)
