import pandas as pd
from pathlib import Path

class ClinicalDataLoader:
    def __init__(self, data_dir="data/raw/clinical_csvs"):
        self.data_dir = Path(data_dir)
    
    def load_all_csvs(self):
        csv_files = list(self.data_dir.glob("*.csv"))
        print(f"\nFound {len(csv_files)} CSV files")
        print("=" * 60)
        
        dfs = []
        for csv in csv_files:
            try:
                df = pd.read_csv(csv)
                print(f"✅ {csv.name}: {df.shape[0]} rows x {df.shape[1]} cols")
                dfs.append(df)
            except Exception as e:
                print(f"❌ Error loading {csv.name}: {e}")
        
        if dfs:
            merged = pd.concat(dfs, ignore_index=True)
            print("=" * 60)
            print(f"📊 TOTAL: {merged.shape[0]} rows x {merged.shape[1]} cols")
            print(f"\nColumns: {list(merged.columns)}")
            print(f"\nFirst 3 rows:")
            print(merged.head(3))
            return merged
        return None
    
    def save_processed(self, df, filename="merged_clinical.csv"):
        output_path = Path("data/processed/clinical") / filename
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"\n💾 Saved to {output_path}")

if __name__ == "__main__":
    loader = ClinicalDataLoader()
    data = loader.load_all_csvs()
    if data is not None:
        loader.save_processed(data)
