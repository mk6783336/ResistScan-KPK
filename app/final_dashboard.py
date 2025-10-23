import streamlit as st
import pandas as pd
import subprocess
import shutil
from pathlib import Path
import tempfile
import joblib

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
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🧬 ResistScan-KPK</h1><p>AI-Powered AMR Prediction for KPK Hospitals | DOST 2024</p></div>', unsafe_allow_html=True)

if not shutil.which("amrfinder"):
    st.error("❌ AMRFinderPlus not found")
    st.stop()

uploaded_file = st.file_uploader("", type=["fna"])
if uploaded_file:
    st.markdown('<div class="upload-box">✅ **' + uploaded_file.name + '** uploaded</div>', unsafe_allow_html=True)
    if st.button("🔍 Predict Resistance", type="primary"):
        with st.spinner("🔬 Analyzing..."):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / uploaded_file.name
                    path.write_bytes(uploaded_file.getvalue())
                    
                    name = uploaded_file.name.lower()
                    org = "Escherichia"
                    if "salmonella" in name: org = "Salmonella"
                    elif "klebsiella" in name: org = "Klebsiella_pneumoniae"
                    
                    result = subprocess.run(["amrfinder", "-n", str(path), "--organism", org, "--plus"], 
                                          capture_output=True, text=True)
                    
                    genes = []
                    for line in result.stdout.split('\n'):
                        if line and not line.startswith('Protein id') and '\t' in line:
                            parts = line.split('\t')
                            if len(parts) > 5: genes.append(parts[5])
                    
                    gene_set = set(genes)
                    preds = {
                        "Colistin": "Resistant" if "mcr-1" in gene_set else "Susceptible",
                        "Ciprofloxacin": "Resistant" if any(g in gene_set for g in ["qnrS1", "gyrA_S83L"]) else "Susceptible",
                        "Ceftriaxone": "Resistant" if any(g in gene_set for g in ["blaTEM-1", "blaCTX-M"]) else "Susceptible"
                    }
                    
                    st.subheader("🩺 Prediction Results")
                    cols = st.columns(3)
                    for i, (abx, status) in enumerate(preds.items()):
                        with cols[i]:
                            cls = "res-high" if status == "Resistant" else "res-low"
                            st.markdown(f"<div style='text-align:center;'><div style='font-size:1.1rem;'>{abx}</div><div class='{cls}'>{status}</div></div>", unsafe_allow_html=True)
                    
                    st.subheader("🧬 Detected Genes")
                    st.code(", ".join(sorted(genes)) if genes else "None", language=None)
            except Exception as e:
                st.error(f"Error: {e}")

st.markdown("""
<div style="margin-top:3rem; padding:1.5rem; background:#f8f9fa; border-radius:12px; text-align:center; color:#666;">
<strong>ResistScan-KPK</strong> | DOST KPK Innovation Grant 2024<br>
Mujahid Ullah, Hazara University | For Ayub Teaching Hospital, HMC Peshawar
</div>
""", unsafe_allow_html=True)
