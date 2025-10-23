import pandas as pd
import numpy as np
import joblib
import shap
import matplotlib.pyplot as plt
from pathlib import Path

def load_model_and_data():
    """Load trained model and test data"""
    print("📂 Loading model and data...")
    
    # Load model
    model = joblib.load("models/clinical/xgboost_v1.pkl")
    encoders = joblib.load("models/clinical/encoders.pkl")
    
    # Load data
    df = pd.read_csv("data/processed/clinical/merged_clinical_complete.csv")
    df_filtered = df[df['resistance_percent'].notna()].copy()
    df_filtered['high_resistance'] = (df_filtered['resistance_percent'] > 50).astype(int)
    df_clean = df_filtered.dropna(subset=['antibiotic']).copy()
    
    # Encode
    df_clean['antibiotic_encoded'] = encoders['antibiotic'].transform(df_clean['antibiotic'].fillna('unknown'))
    df_clean['city_encoded'] = encoders['city'].transform(df_clean['city'].fillna('unknown'))
    df_clean['specimen_encoded'] = encoders['specimen'].transform(df_clean['specimen_source'].fillna('unknown'))
    df_clean['year'] = df_clean['year'].fillna(df_clean['year'].median())
    
    X = df_clean[['antibiotic_encoded', 'city_encoded', 'specimen_encoded', 'year']]
    
    print(f"✅ Loaded model and {len(X)} samples\n")
    
    return model, X, df_clean

def generate_shap_plots(model, X, df_clean):
    """Generate SHAP explainability plots"""
    print("🔍 Generating SHAP explanations...\n")
    
    # Create SHAP explainer
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)
    
    # Create results directory
    results_dir = Path("results/figures/shap")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    feature_names = ['Antibiotic', 'City', 'Specimen', 'Year']
    
    # 1. Summary Plot
    print("📊 Creating SHAP Summary Plot...")
    plt.figure(figsize=(10, 6))
    shap.summary_plot(shap_values, X, feature_names=feature_names, show=False)
    plt.title("SHAP Feature Importance - ResistScan-KPK", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(results_dir / "shap_summary.png", dpi=300, bbox_inches='tight')
    plt.close()
    print(f"   ✅ Saved: {results_dir / 'shap_summary.png'}")
    
    # 2. Bar Plot
    print("📊 Creating SHAP Bar Plot...")
    plt.figure(figsize=(10, 6))
    shap.summary_plot(shap_values, X, feature_names=feature_names, plot_type="bar", show=False)
    plt.title("Mean SHAP Feature Importance", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(results_dir / "shap_bar.png", dpi=300, bbox_inches='tight')
    plt.close()
    print(f"   ✅ Saved: {results_dir / 'shap_bar.png'}")
    
    # 3. Dependence Plot - Most Important Feature
    print("📊 Creating SHAP Dependence Plot...")
    plt.figure(figsize=(10, 6))
    shap.dependence_plot(2, shap_values, X, feature_names=feature_names, show=False)  # Specimen
    plt.title("SHAP Dependence: Specimen Type Impact", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(results_dir / "shap_dependence.png", dpi=300, bbox_inches='tight')
    plt.close()
    print(f"   ✅ Saved: {results_dir / 'shap_dependence.png'}")
    
    # 4. Force Plot for a single prediction (HTML)
    print("📊 Creating SHAP Force Plot...")
    shap.force_plot(
        explainer.expected_value, 
        shap_values[0,:], 
        X.iloc[0,:],
        feature_names=feature_names,
        matplotlib=True,
        show=False
    )
    plt.savefig(results_dir / "shap_force_plot.png", dpi=300, bbox_inches='tight')
    plt.close()
    print(f"   ✅ Saved: {results_dir / 'shap_force_plot.png'}")
    
    print(f"\n✅ All SHAP plots saved to: {results_dir}/\n")

def create_prediction_examples(model, encoders, df_clean):
    """Show example predictions with explanations"""
    print("🔮 Example Predictions:\n")
    print("="*70)
    
    # Select 5 random samples
    samples = df_clean.sample(5, random_state=42)
    
    for idx, row in samples.iterrows():
        antibiotic = row['antibiotic']
        city = row['city'] if pd.notna(row['city']) else 'Unknown'
        specimen = row['specimen_source'] if pd.notna(row['specimen_source']) else 'Unknown'
        year = int(row['year'])
        actual_resistance = row['resistance_percent']
        
        # Prepare input
        X_sample = pd.DataFrame({
            'antibiotic_encoded': [row['antibiotic_encoded']],
            'city_encoded': [row['city_encoded']],
            'specimen_encoded': [row['specimen_encoded']],
            'year': [row['year']]
        })
        
        # Predict
        pred_proba = model.predict_proba(X_sample)[0]
        pred_class = "High Resistance" if pred_proba[1] > 0.5 else "Low Resistance"
        confidence = max(pred_proba) * 100
        
        print(f"\n📋 Sample {idx}:")
        print(f"   Antibiotic: {antibiotic}")
        print(f"   Location: {city}")
        print(f"   Specimen: {specimen}")
        print(f"   Year: {year}")
        print(f"   Actual Resistance: {actual_resistance:.1f}%")
        print(f"   Prediction: {pred_class} ({confidence:.1f}% confidence)")
        print(f"   Probabilities: Low={pred_proba[0]*100:.1f}%, High={pred_proba[1]*100:.1f}%")
    
    print("\n" + "="*70 + "\n")

def main():
    print("="*70)
    print("🔍 SHAP EXPLAINABILITY ANALYSIS - ResistScan-KPK")
    print("="*70)
    print()
    
    # Load model and data
    model, X, df_clean = load_model_and_data()
    
    # Generate SHAP plots
    generate_shap_plots(model, X, df_clean)
    
    # Load encoders
    encoders = joblib.load("models/clinical/encoders.pkl")
    
    # Show prediction examples
    create_prediction_examples(model, encoders, df_clean)
    
    print("="*70)
    print("✅ EXPLAINABILITY ANALYSIS COMPLETE!")
    print("="*70)
    print("\nGenerated files:")
    print("  📊 results/figures/shap/shap_summary.png")
    print("  📊 results/figures/shap/shap_bar.png")
    print("  📊 results/figures/shap/shap_dependence.png")
    print("  📊 results/figures/shap/shap_force_plot.png")
    print("\n🎯 Ready for DOST KPK presentation!\n")

if __name__ == "__main__":
    main()
