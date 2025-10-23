import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
import joblib
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

def prepare_data():
    """Load and prepare data for ML training"""
    print("📂 Loading data...")
    df = pd.read_csv("data/processed/clinical/merged_clinical_complete.csv")
    
    print(f"✅ Loaded {len(df)} records\n")
    
    # Focus on records with resistance data
    df_filtered = df[df['resistance_percent'].notna()].copy()
    print(f"🎯 Using {len(df_filtered)} records with resistance data\n")
    
    # Create binary target: High resistance (>50%) vs Low resistance
    df_filtered['high_resistance'] = (df_filtered['resistance_percent'] > 50).astype(int)
    
    # Select features that have enough data
    feature_cols = ['antibiotic', 'year', 'city', 'specimen_source']
    
    # Keep only rows with these features
    df_clean = df_filtered.dropna(subset=['antibiotic']).copy()
    
    print(f"📊 Training dataset: {len(df_clean)} records")
    print(f"   High resistance cases: {df_clean['high_resistance'].sum()}")
    print(f"   Low resistance cases: {(1-df_clean['high_resistance']).sum()}\n")
    
    return df_clean

def encode_features(df):
    """Encode categorical features"""
    print("🔤 Encoding features...")
    
    encoders = {}
    df_encoded = df.copy()
    
    # Encode antibiotic (most important feature)
    le_ab = LabelEncoder()
    df_encoded['antibiotic_encoded'] = le_ab.fit_transform(df_encoded['antibiotic'].fillna('unknown'))
    encoders['antibiotic'] = le_ab
    
    # Encode city
    le_city = LabelEncoder()
    df_encoded['city_encoded'] = le_city.fit_transform(df_encoded['city'].fillna('unknown'))
    encoders['city'] = le_city
    
    # Encode specimen source
    le_spec = LabelEncoder()
    df_encoded['specimen_encoded'] = le_spec.fit_transform(df_encoded['specimen_source'].fillna('unknown'))
    encoders['specimen'] = le_spec
    
    # Fill year missing values with median
    df_encoded['year'] = df_encoded['year'].fillna(df_encoded['year'].median())
    
    print("✅ Features encoded\n")
    
    return df_encoded, encoders

def train_models(df_encoded):
    """Train multiple models and compare"""
    print("🤖 Training ML models...\n")
    
    # Features
    X = df_encoded[['antibiotic_encoded', 'city_encoded', 'specimen_encoded', 'year']]
    y = df_encoded['high_resistance']
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"   Train set: {len(X_train)} samples")
    print(f"   Test set: {len(X_test)} samples\n")
    
    # Train Random Forest
    print("🌲 Training Random Forest...")
    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight='balanced'
    )
    rf_model.fit(X_train, y_train)
    rf_score = rf_model.score(X_test, y_test)
    print(f"   Accuracy: {rf_score*100:.1f}%")
    
    # Cross-validation
    cv_scores = cross_val_score(rf_model, X, y, cv=5)
    print(f"   Cross-validation: {cv_scores.mean()*100:.1f}% ± {cv_scores.std()*100:.1f}%\n")
    
    # Train XGBoost
    print("⚡ Training XGBoost...")
    xgb_model = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        eval_metric='logloss'
    )
    xgb_model.fit(X_train, y_train)
    xgb_score = xgb_model.score(X_test, y_test)
    print(f"   Accuracy: {xgb_score*100:.1f}%")
    
    cv_scores_xgb = cross_val_score(xgb_model, X, y, cv=5)
    print(f"   Cross-validation: {cv_scores_xgb.mean()*100:.1f}% ± {cv_scores_xgb.std()*100:.1f}%\n")
    
    # Feature importance
    print("📊 Feature Importance (XGBoost):")
    feature_names = ['antibiotic', 'city', 'specimen', 'year']
    importance = xgb_model.feature_importances_
    for name, imp in sorted(zip(feature_names, importance), key=lambda x: x[1], reverse=True):
        print(f"   {name:15s}: {imp:.3f}")
    
    return rf_model, xgb_model, X_test, y_test

def save_models(rf_model, xgb_model, encoders):
    """Save trained models"""
    print("\n💾 Saving models...")
    
    models_dir = Path("models/clinical")
    models_dir.mkdir(parents=True, exist_ok=True)
    
    joblib.dump(rf_model, models_dir / "random_forest_v1.pkl")
    joblib.dump(xgb_model, models_dir / "xgboost_v1.pkl")
    joblib.dump(encoders, models_dir / "encoders.pkl")
    
    print(f"   ✅ Models saved to {models_dir}/\n")

def main():
    print("="*60)
    print("🧬 ResistScan-KPK: ML MODEL TRAINING")
    print("="*60)
    print()
    
    # Prepare data
    df = prepare_data()
    
    # Encode features
    df_encoded, encoders = encode_features(df)
    
    # Train models
    rf_model, xgb_model, X_test, y_test = train_models(df_encoded)
    
    # Save models
    save_models(rf_model, xgb_model, encoders)
    
    print("="*60)
    print("✅ TRAINING COMPLETE!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Run SHAP explainability analysis")
    print("  2. Deploy dashboard with predictions")
    print("  3. Test with new data\n")

if __name__ == "__main__":
    main()
