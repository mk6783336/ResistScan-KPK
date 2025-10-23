import sys
sys.path.append('src')
from clinical.data_loader import ClinicalDataLoader

print("🔍 ResistScan-KPK Data Inspector\n")
loader = ClinicalDataLoader()
data = loader.load_all_csvs()

if data is not None:
    loader.save_processed(data)
    print("\n✅ Success! Data saved to data/processed/clinical/")
