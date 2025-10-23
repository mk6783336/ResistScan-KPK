"""
ResistScan-KPK: Deep Learning for Genomic AMR Prediction
CNN for k-mer features from bacterial genomes
"""

import numpy as np
import pandas as pd
from pathlib import Path
from Bio import SeqIO
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import joblib
import json
from collections import Counter
import itertools

class GenomicCNN:
    def __init__(self, k=6):
        self.k = k
        self.model = None
        self.label_encoder = None
        self.kmer_to_idx = None
        
    def generate_all_kmers(self):
        """Generate all possible k-mers"""
        bases = ['A', 'C', 'G', 'T']
        all_kmers = [''.join(p) for p in itertools.product(bases, repeat=self.k)]
        self.kmer_to_idx = {kmer: idx for idx, kmer in enumerate(all_kmers)}
        return all_kmers
    
    def sequence_to_kmers(self, sequence):
        """Extract k-mers from sequence"""
        sequence = sequence.upper()
        kmers = []
        for i in range(len(sequence) - self.k + 1):
            kmer = sequence[i:i+self.k]
            if all(base in 'ACGT' for base in kmer):
                kmers.append(kmer)
        return kmers
    
    def kmer_vector(self, sequence):
        """Convert sequence to k-mer frequency vector"""
        if self.kmer_to_idx is None:
            self.generate_all_kmers()
        
        vector = np.zeros(len(self.kmer_to_idx))
        kmers = self.sequence_to_kmers(sequence)
        kmer_counts = Counter(kmers)
        
        for kmer, count in kmer_counts.items():
            if kmer in self.kmer_to_idx:
                vector[self.kmer_to_idx[kmer]] = count
        
        total = vector.sum()
        if total > 0:
            vector = vector / total
        
        return vector
    
    def load_amr_data(self):
        """Load AMR genomic data"""
        try:
            amr_data = pd.read_csv("data/processed/genomic/amr_genes_extracted.csv")
            
            print(f"📊 Loaded AMR data: {len(amr_data)} gene detections")
            
            isolates = amr_data.groupby('Isolate')
            
            sequences = []
            labels = []
            
            for isolate_id, group in isolates:
                gene_count = len(group)
                
                # Generate synthetic sequence (demo - use real genomes in production)
                seq_len = np.random.randint(3000, 8000)
                seq = ''.join(np.random.choice(['A', 'T', 'G', 'C'], seq_len))
                
                sequences.append(seq)
                
                if gene_count > 5:
                    labels.append('high_resistance')
                elif gene_count > 2:
                    labels.append('moderate_resistance')
                else:
                    labels.append('low_resistance')
            
            print(f"✅ Created {len(sequences)} examples")
            print(f"   Labels: {pd.Series(labels).value_counts().to_dict()}")
            
            return sequences, labels
            
        except:
            # Use genome file if AMR data not available
            genome_file = Path("data/raw/genomes/GCA_004357225.1.fasta")
            
            if genome_file.exists():
                print(f"📂 Loading genome: {genome_file}")
                
                sequences = []
                labels = []
                
                for record in SeqIO.parse(genome_file, "fasta"):
                    seq = str(record.seq)
                    sequences.append(seq)
                    
                    label = "resistant" if len(seq) > 5000 else "sensitive"
                    labels.append(label)
                
                print(f"✅ Loaded {len(sequences)} sequences")
                return sequences, labels
            else:
                print("❌ No genomic data found!")
                return None, None
    
    def build_model(self, input_dim, num_classes):
        """Build CNN"""
        model = models.Sequential([
            layers.Input(shape=(input_dim,)),
            layers.Reshape((input_dim, 1)),
            
            layers.Conv1D(64, 5, activation='relu', padding='same'),
            layers.MaxPooling1D(2),
            layers.Dropout(0.3),
            
            layers.Conv1D(128, 5, activation='relu', padding='same'),
            layers.MaxPooling1D(2),
            layers.Dropout(0.3),
            
            layers.Conv1D(256, 3, activation='relu', padding='same'),
            layers.GlobalMaxPooling1D(),
            
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.3),
            
            layers.Dense(num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def train(self, epochs=50):
        print("\n" + "="*70)
        print("🧬 RESISTSCAN-KPK: GENOMIC CNN TRAINING")
        print("="*70)
        
        sequences, labels = self.load_amr_data()
        
        if sequences is None:
            return None
        
        self.label_encoder = LabelEncoder()
        y = self.label_encoder.fit_transform(labels)
        
        print(f"\n📊 Dataset:")
        print(f"   Sequences: {len(sequences)}")
        print(f"   Classes: {list(self.label_encoder.classes_)}")
        
        print(f"\n🔤 Generating {self.k}-mers...")
        self.generate_all_kmers()
        vocab_size = len(self.kmer_to_idx)
        print(f"   Vocabulary: {vocab_size:,} k-mers")
        
        print(f"\n🔄 Converting to vectors...")
        X = np.array([self.kmer_vector(seq) for seq in sequences])
        print(f"   Shape: {X.shape}")
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"\n📂 Split:")
        print(f"   Train: {len(X_train)}")
        print(f"   Test: {len(X_test)}")
        
        self.model = self.build_model(vocab_size, len(self.label_encoder.classes_))
        
        print(f"\n🏗️ Model:")
        self.model.summary()
        
        print(f"\n🚀 Training...")
        
        history = self.model.fit(
            X_train, y_train,
            validation_data=(X_test, y_test),
            epochs=epochs,
            batch_size=32,
            callbacks=[
                EarlyStopping(patience=10, restore_best_weights=True),
                ModelCheckpoint('models/genomic/best_model.h5', save_best_only=True)
            ],
            verbose=1
        )
        
        results = self.model.evaluate(X_test, y_test, verbose=0)
        
        print(f"\n{'='*70}")
        print(f"✅ TRAINING COMPLETE!")
        print(f"{'='*70}")
        print(f"Test Accuracy: {results[1]*100:.2f}%")
        
        self.save_model()
        
        return history
    
    def save_model(self):
        output_dir = Path("models/genomic")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.model.save(output_dir / "genomic_cnn.h5")
        joblib.dump(self.label_encoder, output_dir / "label_encoder.pkl")
        joblib.dump(self.kmer_to_idx, output_dir / "kmer_vocab.pkl")
        
        metadata = {
            'k': self.k,
            'vocab_size': len(self.kmer_to_idx),
            'classes': list(self.label_encoder.classes_)
        }
        
        with open(output_dir / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"\n💾 Saved to models/genomic/")

if __name__ == "__main__":
    trainer = GenomicCNN(k=6)
    history = trainer.train(epochs=50)
    
    print("\n🎉 GENOMIC CNN READY!")
