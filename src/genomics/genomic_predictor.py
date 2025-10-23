"""
Genomic CNN Prediction Module for Dashboard
"""

import tensorflow as tf
import joblib
import numpy as np
from pathlib import Path
from collections import Counter
import json

class GenomicPredictor:
    def __init__(self):
        model_dir = Path("models/genomic")
        
        self.model = tf.keras.models.load_model(model_dir / "genomic_cnn.h5")
        self.label_encoder = joblib.load(model_dir / "label_encoder.pkl")
        self.kmer_to_idx = joblib.load(model_dir / "kmer_vocab.pkl")
        
        with open(model_dir / "metadata.json") as f:
            self.metadata = json.load(f)
        
        self.k = self.metadata['k']
    
    def sequence_to_kmers(self, sequence):
        sequence = sequence.upper()
        kmers = []
        for i in range(len(sequence) - self.k + 1):
            kmer = sequence[i:i+self.k]
            if all(base in 'ACGT' for base in kmer):
                kmers.append(kmer)
        return kmers
    
    def kmer_vector(self, sequence):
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
    
    def predict(self, sequence):
        """Predict AMR level from genome sequence"""
        X = self.kmer_vector(sequence).reshape(1, -1)
        
        predictions = self.model.predict(X, verbose=0)
        predicted_class_idx = np.argmax(predictions[0])
        predicted_class = self.label_encoder.classes_[predicted_class_idx]
        confidence = predictions[0][predicted_class_idx] * 100
        
        return {
            'prediction': predicted_class,
            'confidence': confidence,
            'probabilities': {
                cls: prob * 100 
                for cls, prob in zip(self.label_encoder.classes_, predictions[0])
            }
        }

# Test
if __name__ == "__main__":
    predictor = GenomicPredictor()
    
    # Test sequence
    test_seq = 'ATGCATGCATGCATGCATGCATGC' * 100
    result = predictor.predict(test_seq)
    
    print(f"Prediction: {result['prediction']}")
    print(f"Confidence: {result['confidence']:.2f}%")
    print(f"Probabilities: {result['probabilities']}")
