#!/bin/bash
set -e

echo "☁️  Preparing ResistScan-KPK for Streamlit Community Cloud..."

cd ~/ResistScan-KPK

# ----------------------------
# STEP 1: DOWNLOAD AMRFINDER BINARY (CORRECT URL)
# ----------------------------
echo "📥 Downloading AMRFinderPlus binary..."
# Use the correct, working URL from NCBI
wget -O amrfinder.tar.gz "https://github.com/ncbi/amr/releases/latest/download/amrfinderplus-linux.tar.gz"
tar -xzf amrfinder.tar.gz
mv amrfinderplus-linux/amrfinder ./
chmod +x amrfinder
rm -rf amrfinder.tar.gz amrfinderplus-linux

# ----------------------------
# STEP 2: UPDATE DASHBOARD WITH MODERN UI + LOCAL BINARY
# ----------------------------
echo "🖥️  Updating dashboard with modern UI and local binary..."
cat > app/final_dashboard.py << 'DASH'
import streamlit as st
import pandas as pd
import subprocess
from pathlib import Path
import tempfile

# Modern UI
st.set_page_config(page_title="ResistScan-KPK", page_icon="🧬", layout="wide")
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .hero { background: linear-gradient(135deg, #2E86AB 0%, #1A5F7A 100%); padding: 3rem; border-radius: 16px; color: white; margin-bottom: 2rem; text-align: center; }
    .hero h1 { font-size: 2.8rem; font-weight: 700; }
    .res-high { background: #ffebee; color: #c62828; padding: 0.4rem 0.8rem; border-radius: 20px; font-weight: 600; }
    .res-low { background: #e8f5e9; color: #2e7d32; padding: 0.4rem 0.8rem; border-radius: 20px; font-weight: 600; }
    .upload-box { border: 2px dashed #2E86AB; border-radius: 12px; padding: 2rem; text-align: center; background: #f8fdff; }
    .footer { margin-top: 3rem; padding: 1.5rem; background: #f8f9fa; border-radius: 12px; text-align: center; color: #666; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🧬 ResistScan-KPK</h1><p>AI-Powered AMR Prediction for KPK Hospitals | DOST 2024</p></div>', unsafe_allow_html=True)

# Use local binary
AMRFINDER_PATH = "./amrfinder"
if not Path(AMRFINDER_PATH).exists():
    st.error("❌ AMRFinderPlus binary not found. Contact developer.")
    st.stop()

uploaded_file = st.file_uploader("Upload bacterial genome (.fna)", type=["fna"], label_visibility="collapsed")
if uploaded_file:
    st.markdown('<div class="upload-box">✅ <strong>' + uploaded_file.name + '</strong> uploaded</div>', unsafe_allow_html=True)
    if st.button("🔍 Predict Antibiotic Resistance", type="primary", use_container_width=True):
        with st.spinner("🔬 Analyzing genome..."):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    genome_path = Path(tmp) / uploaded_file.name
                    genome_path.write_bytes(uploaded_file.getvalue())
                    
                    name = uploaded_file.name.lower()
                    organism = "Escherichia"
                    if "salmonella" in name: organism = "Salmonella"
                    elif "klebsiella" in name: organism = "Klebsiella_pneumoniae"
                    
                    result = subprocess.run([
                        AMRFINDER_PATH, "-n", str(genome_path),
                        "--organism", organism, "--plus"
                    ], capture_output=True, text=True)
                    
                    if result.returncode != 0:
                        st.error("❌ Analysis failed")
                        st.stop()
                    
                    genes = []
                    for line in result.stdout.split('\n'):
                        if line and not line.startswith('Protein id') and '\t' in line:
                            parts = line.split('\t')
                            if len(parts) > 5:
                                genes.append(parts[5])
                    
                    gene_set = set(genes)
                    preds = {
                        "Colistin": "Resistant" if "mcr-1" in gene_set else "Susceptible",
                        "Ciprofloxacin": "Resistant" if any(g in gene_set for g in ["qnrS1", "gyrA_S83L"]) else "Susceptible",
                        "Ceftriaxone": "Resistant" if any(g in gene_set for g in ["blaTEM-1", "blaCTX-M"]) else "Susceptible"
                    }
                    
                    st.subheader("🩺 Clinical Prediction")
                    cols = st.columns(3)
                    for i, (abx, status) in enumerate(preds.items()):
                        with cols[i]:
                            cls = "res-high" if status == "Resistant" else "res-low"
                            st.markdown(f"<div style='text-align:center;'><div style='font-size:1.1rem;'>{abx}</div><div class='{cls}'>{status}</div></div>", unsafe_allow_html=True)
                    
                    st.subheader("🧬 Detected AMR Genes")
                    st.code(", ".join(sorted(genes)) if genes else "None", language=None)
            except Exception as e:
                st.error(f"Error: {e}")

st.markdown("""
<div class="footer">
    <strong>ResistScan-KPK</strong> | DOST KPK Innovation Grant 2024<br>
    Mujahid Ullah, Hazara University | For Ayub Teaching Hospital, HMC Peshawar
</div>
""", unsafe_allow_html=True)
DASH

# ----------------------------
# STEP 3: CREATE requirements.txt
# ----------------------------
cat > requirements.txt << 'REQ'
streamlit==1.50.0
pandas==2.3.3
biopython==1.85
xgboost==3.0.5
joblib==1.5.2
numpy==1.24.3
scikit-learn==1.3.0
REQ

# ----------------------------
# STEP 4: GIT SETUP & PUSH
# ----------------------------
echo "🔗 Setting up Git and pushing to GitHub..."

# Initialize if needed
if [ ! -d ".git" ]; then
    git init
    git branch -M main
fi

# Add remote (replace with your repo)
git remote add origin https://github.com/mk6783336/ResistScan-KPK.git 2>/dev/null || true

# Stage all
git add .
git config user.name "Mujahid Ullah"
git config user.email "usermuja@proton.me"

# Commit and push
git commit -m "Deploy ResistScan-KPK to Streamlit Cloud" || echo "No changes to commit"
git push -u origin main --force

echo "✅ Deployed to GitHub! Now go to https://streamlit.io/cloud to deploy."
