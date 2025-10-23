#!/usr/bin/env python3
"""
AMR Distribution Analysis for ResistScan-KPK
Generates scientific visualizations and summary tables from AMRFinderPlus output
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path
import json

plt.rcParams.update({'font.size': 12})
sns.set_style("whitegrid")

INPUT_CSV = Path("data/processed/genomic/amr_annotations.csv")
OUTPUT_DIR = Path("results/analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def load_and_prepare_data():
    df = pd.read_csv(INPUT_CSV)
    def map_species(name):
        n = str(name).lower()
        if 'ecoli' in n: return 'E. coli'
        elif 'klebsiella' in n: return 'K. pneumoniae'
        elif 'salmonella' in n: return 'Salmonella'
        else: return 'Other'
    df['species'] = df['sequence_name'].apply(map_species)
    df['resistance_class'] = df['resistance_class'].astype(str).fillna('Unknown')
    return df

def create_summary_tables(df):
    gene_summary = df['gene_symbol'].value_counts().reset_index()
    gene_summary.columns = ['Gene', 'Count']
    gene_summary.to_csv(OUTPUT_DIR / "top_genes.csv", index=False)

    class_species = pd.crosstab(df['species'], df['resistance_class'])
    class_species.to_csv(OUTPUT_DIR / "resistance_by_species.csv")

    metadata = {
        "total_genomes": df['sequence_name'].nunique(),
        "total_genes": len(df),
        "species_distribution": df['species'].value_counts().to_dict(),
        "top_10_genes": df['gene_symbol'].value_counts().head(10).to_dict(),
        "resistance_classes": df['resistance_class'].value_counts().to_dict()
    }
    with open(OUTPUT_DIR / "analysis_summary.json", "w") as f:
        json.dump(metadata, f, indent=2)
    return gene_summary, class_species

def plot_top_genes(df):
    top_genes = df['gene_symbol'].value_counts().head(15)
    plt.figure(figsize=(12, 8))
    sns.barplot(x=top_genes.values, y=top_genes.index, palette="viridis")
    plt.title("Top 15 AMR Genes Detected in KPK Clinical Isolates", fontsize=16)
    plt.xlabel("Number of Genomes")
    plt.ylabel("AMR Gene")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top_genes.png", dpi=300)
    plt.close()

def plot_resistance_by_species(df):
    top_classes = df['resistance_class'].value_counts().head(10).index
    df_filtered = df[df['resistance_class'].isin(top_classes)]
    plt.figure(figsize=(14, 8))
    sns.countplot(data=df_filtered, x='resistance_class', hue='species')
    plt.title("Resistance Classes by Pathogen Species", fontsize=16)
    plt.xlabel("Resistance Class")
    plt.ylabel("Number of Genes")
    plt.xticks(rotation=45, ha='right')
    plt.legend(title='Species')
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "resistance_by_species.png", dpi=300)
    plt.close()

def create_heatmap(df):
    top_genes = df['gene_symbol'].value_counts().head(20).index
    df_top = df[df['gene_symbol'].isin(top_genes)]
    heatmap_data = df_top.groupby(['species', 'gene_symbol']).size().unstack(fill_value=0)
    heatmap_data = (heatmap_data > 0).astype(int)
    plt.figure(figsize=(16, 8))
    sns.heatmap(heatmap_data, annot=True, cmap="Blues", cbar_kws={'label': 'Gene Present'})
    plt.title("AMR Gene Presence/Absence by Species (Top 20 Genes)", fontsize=16)
    plt.xlabel("AMR Gene")
    plt.ylabel("Species")
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "gene_presence_heatmap.png", dpi=300)
    plt.close()

def create_cooccurrence_network(df):
    df = df.dropna(subset=['resistance_class'])
    genome_classes = df.groupby('sequence_name')['resistance_class'].apply(lambda x: list(set(map(str, x)))).reset_index()
    cooccurrence = {}
    for classes in genome_classes['resistance_class']:
        for i, cls1 in enumerate(classes):
            for cls2 in classes[i+1:]:
                pair = tuple(sorted(map(str, [cls1, cls2])))
                cooccurrence[pair] = cooccurrence.get(pair, 0) + 1
    top_co = sorted(cooccurrence.items(), key=lambda x: x[1], reverse=True)[:10]
    if top_co:
        pairs, counts = zip(*top_co)
        x_labels = [f"{a}\n&\n{b}" for a, b in pairs]
        plt.figure(figsize=(12, 6))
        plt.bar(range(len(counts)), counts, color='salmon')
        plt.xticks(range(len(counts)), x_labels, rotation=45, ha='right')
        plt.ylabel("Number of Genomes")
        plt.title("Top Resistance Class Co-occurrences", fontsize=16)
        plt.tight_layout()
        plt.savefig(OUTPUT_DIR / "cooccurrence.png", dpi=300)
        plt.close()

def main():
    print("🔬 Starting AMR Distribution Analysis...")
    df = load_and_prepare_data()
    print(f"📊 Loaded {len(df)} AMR genes from {df['sequence_name'].nunique()} genomes")
    create_summary_tables(df)
    plot_top_genes(df)
    plot_resistance_by_species(df)
    create_heatmap(df)
    create_cooccurrence_network(df)
    print("\n✅ All analyses completed successfully.")
    print(f"📁 Results saved in: {OUTPUT_DIR.resolve()}")

if __name__ == "__main__":
    main()
