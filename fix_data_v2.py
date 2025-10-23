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
    
    csv_dir = Path("data/raw/clinical_csvs")
    all_files = list(csv_dir.glob("*.csv"))
    
    print(f"Found {len(all_files)} files\n")
    
    dataframes = []
    
    for f in all_files:
        try:
            df = pd.read_csv(f)
            print(f"✅ {f.name}: {len(df)} rows")
            dataframes.append(df)
        except:
            try:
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
    
    print(f"\n📊 Total rows: {len(merged)}")
    print(f"📋 Columns: {list(merged.columns)}\n")
    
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
    
    # Fix duplicate columns (species appears twice)
    if 'species' in merged.columns:
        # Combine species columns if there are multiple
        species_cols = [col for col in merged.columns if 'species' in col.lower()]
        if len(species_cols) > 1:
            print(f"⚠️  Found multiple species columns: {species_cols}")
            # Merge them
            merged['species'] = merged[species_cols[0]].fillna(merged[species_cols[1]] if len(species_cols) > 1 else '')
            # Drop duplicates
            for col in species_cols[1:]:
                merged = merged.drop(columns=[col])
    
    # Fix resistance values
    if 'resistance_percent' in merged.columns:
        merged['resistance_percent'] = merged['resistance_percent'].apply(fix_resistance_value)
    
    # Fix year ranges (2017-2019 -> 2017)
    if 'year' in merged.columns:
        merged['year'] = merged['year'].astype(str).str.split('-').str[0]
        merged['year'] = pd.to_numeric(merged['year'], errors='coerce')
    
    # Remove completely empty rows
    merged = merged.dropna(how='all')
    
    print(f"📊 Cleaned rows: {len(merged)}\n")
    print("="*60)
    
    # Show stats (safely)
    if 'species' in merged.columns:
        unique_species = merged['species'].dropna().nunique()
        print(f"🦠 Unique species: {unique_species}")
        print("\nTop 10 species:")
        print(merged['species'].value_counts().head(10))
    
    if 'antibiotic' in merged.columns:
        unique_abs = merged['antibiotic'].dropna().nunique()
        print(f"\n💊 Unique antibiotics: {unique_abs}")
        print("\nTop 10 antibiotics:")
        print(merged['antibiotic'].value_counts().head(10))
    
    if 'resistance_percent' in merged.columns:
        res = merged['resistance_percent'].dropna()
        if len(res) > 0:
            print(f"\n📈 Resistance stats:")
            print(f"   Mean: {res.mean():.1f}%")
            print(f"   Median: {res.median():.1f}%")
            print(f"   Range: {res.min():.1f}% - {res.max():.1f}%")
            print(f"   Records with resistance data: {len(res)}/{len(merged)}")
    
    # Save
    output = Path("data/processed/clinical/merged_clinical_complete.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output, index=False)
    
    print(f"\n💾 Saved to: {output}")
    print(f"✅ Done! {len(merged)} records ready for ML\n")
    
    # Show final column structure
    print("Final columns:")
    for col in merged.columns:
        non_null = merged[col].notna().sum()
        print(f"  {col:30s}: {non_null}/{len(merged)} filled")

if __name__ == "__main__":
    main()
