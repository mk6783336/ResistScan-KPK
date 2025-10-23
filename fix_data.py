import pandas as pd
import numpy as np
from pathlib import Path

def fix_resistance_value(val):
    """Convert >50, >90 etc to numbers"""
    if pd.isna(val) or val == '':
        return np.nan
    
    s = str(val).replace('%', '').replace('>', '').strip()
    
    # Handle ranges like "40-100"
    if '-' in s and s.count('-') == 1:
        try:
            parts = s.split('-')
            return (float(parts[0]) + float(parts[1])) / 2
        except:
            return np.nan
    
    try:
        return float(s)
    except:
        return np.nan

def main():
    print("🔧 Fixing and merging AMR data...\n")
    
    # Load all CSV files
    csv_dir = Path("data/raw/clinical_csvs")
    all_files = list(csv_dir.glob("*.csv"))
    
    print(f"Found {len(all_files)} files")
    
    dataframes = []
    
    for f in all_files:
        try:
            # Try normal loading first
            df = pd.read_csv(f)
            print(f"✅ {f.name}: {len(df)} rows")
            dataframes.append(df)
        except:
            try:
                # Try with error handling
                df = pd.read_csv(f, on_bad_lines='skip', encoding='latin-1')
                print(f"⚠️  {f.name}: {len(df)} rows (fixed)")
                dataframes.append(df)
            except Exception as e:
                print(f"❌ {f.name}: Failed - {e}")
    
    if not dataframes:
        print("\n❌ No data loaded!")
        return
    
    # Merge
    merged = pd.concat(dataframes, ignore_index=True)
    
    print(f"\n📊 Total rows before cleaning: {len(merged)}")
    
    # Standardize column names
    col_map = {
        'Species': 'species',
        'Antibiotics': 'antibiotic', 
        'Resistance %': 'resistance_percent',
        'Sample Size': 'sample_size',
        'Year': 'year',
        'City': 'city',
        'Specimen Source': 'specimen_source',
        'organism': 'species'
    }
    
    merged = merged.rename(columns=col_map)
    
    # Fix resistance values
    if 'resistance_percent' in merged.columns:
        merged['resistance_percent'] = merged['resistance_percent'].apply(fix_resistance_value)
    
    # Fix year ranges (2017-2019 -> 2017)
    if 'year' in merged.columns:
        merged['year'] = merged['year'].astype(str).str.split('-').str[0]
        merged['year'] = pd.to_numeric(merged['year'], errors='coerce')
    
    # Remove completely empty rows
    merged = merged.dropna(how='all')
    
    print(f"📊 Total rows after cleaning: {len(merged)}\n")
    
    # Show stats
    print("="*60)
    if 'species' in merged.columns:
        print(f"🦠 Unique species: {merged['species'].nunique()}")
        print("\nTop 10:")
        print(merged['species'].value_counts().head(10))
    
    if 'antibiotic' in merged.columns:
        print(f"\n💊 Unique antibiotics: {merged['antibiotic'].nunique()}")
        print("\nTop 10:")
        print(merged['antibiotic'].value_counts().head(10))
    
    if 'resistance_percent' in merged.columns:
        res = merged['resistance_percent'].dropna()
        if len(res) > 0:
            print(f"\n📈 Resistance stats:")
            print(f"   Mean: {res.mean():.1f}%")
            print(f"   Range: {res.min():.1f}% - {res.max():.1f}%")
    
    # Save
    output = Path("data/processed/clinical/merged_clinical_complete.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output, index=False)
    
    print(f"\n💾 Saved to: {output}")
    print(f"✅ Done! {len(merged)} records ready for ML")

if __name__ == "__main__":
    main()
