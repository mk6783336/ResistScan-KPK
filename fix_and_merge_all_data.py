import pandas as pd
import numpy as np
from pathlib import Path
import re

def clean_resistance_value(val):
    """Convert various resistance formats to numeric"""
    if pd.isna(val):
        return np.nan
    
    val_str = str(val).strip()
    
    # Handle ranges like ">50", ">90", "40-100"
    if '>' in val_str:
        return float(val_str.replace('>', ''))
    elif '-' in val_str and val_str.count('-') == 1:
        # Take midpoint of range
        parts = val_str.split('-')
        try:
            return (float(parts[0]) + float(parts[1])) / 2
        except:
            return np.nan
    elif '%' in val_str:
        return float(val_str.replace('%', ''))
    else:
        try:
            return float(val_str)
        except:
            return np.nan

def fix_csv_encoding(file_path):
    """Auto-detect and fix encoding issues"""
    encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
    
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc, on_bad_lines='skip')
            return df
        except:
            continue
    
    # Last resort: read as text and clean
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
        
        # Remove problematic lines
        clean_lines = [line for line in lines if line.count(',') >= 5]
        
        # Write temp file
        temp_path = file_path.parent / f"temp_{file_path.name}"
        with open(temp_path, 'w') as f:
            f.writelines(clean_lines)
        
        df = pd.read_csv(temp_path, on_bad_lines='skip')
        temp_path.unlink()  # Delete temp file
        return df
    except Exception as e:
        print(f"❌ Could not fix {file_path.name}: {e}")
        return None

def standardize_columns(df):
    """Standardize column names across different datasets"""
    
    # Column name mappings
    col_mapping = {
        'Species': 'species',
        'Antibiotics': 'antibiotic',
        'Resistance %': 'resistance_percent',
        'Sample Size': 'sample_size',
        'Year': 'year',
        'City': 'city',
        'Specimen Source': 'specimen_source',
        'organism': 'species'
    }
    
    df.columns = df.columns.str.strip()
    df = df.rename(columns=col_mapping)
    
    # Ensure essential columns exist
    essential_cols = ['species', 'antibiotic', 'resistance_percent', 
                     'sample_size', 'year', 'city', 'specimen_source']
    
    for col in essential_cols:
        if col not in df.columns:
            df[col] = np.nan
    
    return df[essential_cols]

def clean_and_merge_all():
    """Main function to fix and merge all CSV files"""
    
    print("="*80)
    print("🔧 AUTO-FIXING AND MERGING ALL AMR DATA")
    print("="*80)
    
    data_dir = Path("data/raw/clinical_csvs")
    csv_files = list(data_dir.glob("*.csv"))
    
    print(f"\n📂 Found {len(csv_files)} CSV files")
    
    all_dataframes = []
    file_stats = []
    
    for csv_file in csv_files:
        print(f"\n🔍 Processing: {csv_file.name}")
        
        # Try to load and fix
        df = fix_csv_encoding(csv_file)
        
        if df is None:
            print(f"   ⚠️  Skipped (unfixable)")
            continue
        
        original_rows = len(df)
        
        # Standardize columns
        df = standardize_columns(df)
        
        # Clean resistance values
        if 'resistance_percent' in df.columns:
            df['resistance_percent'] = df['resistance_percent'].apply(clean_resistance_value)
        
        # Remove completely empty rows
        df = df.dropna(how='all')
        
        # Extract year range start
        if 'year' in df.columns:
            df['year'] = df['year'].astype(str).str.split('-').str[0]
            df['year'] = pd.to_numeric(df['year'], errors='coerce')
        
        final_rows = len(df)
        
        print(f"   ✅ Loaded: {original_rows} → {final_rows} rows")
        print(f"   📊 Columns: {', '.join(df.columns)}")
        
        all_dataframes.append(df)
        file_stats.append({
            'file': csv_file.name,
            'original_rows': original_rows,
            'final_rows': final_rows,
            'resistance_data_points': df['resistance_percent'].notna().sum()
        })
    
    # Merge all dataframes
    if all_dataframes:
        merged = pd.concat(all_dataframes, ignore_index=True)
        
        print("\n" + "="*80)
        print("📊 MERGED DATASET SUMMARY")
        print("="*80)
        print(f"Total Records: {len(merged)}")
        print(f"Total Features: {merged.shape[1]}")
        print(f"\nData completeness:")
        print(merged.notna().sum())
        
        print(f"\n🦠 Unique Species: {merged['species'].nunique()}")
        print(f"💊 Unique Antibiotics: {merged['antibiotic'].nunique()}")
        print(f"📍 Cities: {merged['city'].nunique()}")
        print(f"📅 Year Range: {merged['year'].min():.0f} - {merged['year'].max():.0f}")
        
        print("\n🧬 Top 10 Organisms:")
        print(merged['species'].value_counts().head(10))
        
        print("\n💊 Top 10 Antibiotics:")
        print(merged['antibiotic'].value_counts().head(10))
        
        # Save merged data
        output_path = Path("data/processed/clinical/merged_clinical_complete.csv")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(output_path, index=False)
        
        print(f"\n💾 Saved to: {output_path}")
        
        # Save file statistics
        stats_df = pd.DataFrame(file_stats)
        stats_path = Path("data/processed/clinical/data_sources_stats.csv")
        stats_df.to_csv(stats_path, index=False)
        
        print(f"📋 File statistics saved to: {stats_path}")
        
        # Generate data quality report
        print("\n" + "="*80)
        print("📈 DATA QUALITY REPORT")
        print("="*80)
        
        quality_metrics = {
            'Total Records': len(merged),
            'Records with Resistance %': merged['resistance_percent'].notna().sum(),
            'Records with Sample Size': merged['sample_size'].notna().sum(),
            'Records with Year': merged['year'].notna().sum(),
            'Records with City': merged['city'].notna().sum(),
            'Complete Records (all fields)': merged.notna().all(axis=1).sum(),
            'Partial Records': (merged.notna().sum(axis=1) >= 4).sum()
        }
        
        for metric, value in quality_metrics.items():
            percentage = (value / len(merged)) * 100 if len(merged) > 0 else 0
            print(f"  {metric:35s}: {value:5d} ({percentage:5.1f}%)")
        
        print("\n✅ ALL DATA SUCCESSFULLY MERGED!")
        
        return merged
    
    else:
        print("\n❌ No data could be loaded!")
        return None

if __name__ == "__main__":
    merged_data = clean_and_merge_all()
