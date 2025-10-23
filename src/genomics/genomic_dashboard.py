import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

def show_genomic_page():
    st.header("🧬 Genomic AMR Analysis - Salmonella Isolates")
    
    try:
        # Load extracted AMR gene data
        amr_genes = pd.read_csv("data/processed/genomic/amr_genes_extracted.csv")
        gene_summary = pd.read_csv("data/processed/genomic/gene_summary.csv")
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("🦠 Isolates", amr_genes['Isolate'].nunique())
        col2.metric("🧬 AMR Genes", len(amr_genes))
        col3.metric("🔬 Unique Genes", amr_genes['Gene'].nunique())
        col4.metric("🗺️ Locations", amr_genes['Location'].nunique())
        
        st.success(f"✅ Analyzed {len(amr_genes):,} AMR gene detections from Salmonella isolates")
        
        st.markdown("---")
        
        # Tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 Gene Frequency", 
            "🗺️ Geographic", 
            "🧪 Isolation Source",
            "🔍 Gene Browser",
            "📋 Raw Data"
        ])
        
        with tab1:
            st.subheader("🧬 Top AMR Genes Detected")
            
            top_genes = gene_summary.head(25)
            
            fig = px.bar(
                top_genes,
                x='Count',
                y='Gene',
                orientation='h',
                color='Count',
                color_continuous_scale='Reds',
                title=f"Top 25 AMR Genes (out of {len(gene_summary)} total)",
                labels={'Count': 'Number of Isolates', 'Gene': 'Resistance Gene'}
            )
            fig.update_layout(height=600)
            st.plotly_chart(fig, use_container_width=True)
            
            # Gene categories
            st.markdown("### 🔬 Gene Status Distribution")
            status_counts = amr_genes['Status'].value_counts()
            
            fig2 = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Gene Detection Status"
            )
            st.plotly_chart(fig2, use_container_width=True)
        
        with tab2:
            st.subheader("🗺️ Geographic Distribution of AMR Genes")
            
            if not amr_genes['Location'].isna().all():
                location_counts = amr_genes['Location'].value_counts().head(15)
                
                fig = px.bar(
                    x=location_counts.index,
                    y=location_counts.values,
                    labels={'x': 'Location', 'y': 'AMR Gene Detections'},
                    title="AMR Genes by Location (Top 15)"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Gene-location heatmap
                st.markdown("### 🔥 Gene-Location Heatmap")
                
                top_locations = amr_genes['Location'].value_counts().head(10).index
                top_genes_list = gene_summary.head(15)['Gene'].tolist()
                
                filtered = amr_genes[
                    (amr_genes['Location'].isin(top_locations)) & 
                    (amr_genes['Gene'].isin(top_genes_list))
                ]
                
                heatmap_data = filtered.groupby(['Location', 'Gene']).size().reset_index(name='Count')
                heatmap_pivot = heatmap_data.pivot(index='Location', columns='Gene', values='Count').fillna(0)
                
                fig3 = px.imshow(
                    heatmap_pivot,
                    labels=dict(x="Gene", y="Location", color="Count"),
                    color_continuous_scale='Reds',
                    title="AMR Gene Distribution by Location"
                )
                st.plotly_chart(fig3, use_container_width=True)
        
        with tab3:
            st.subheader("🧪 Isolation Sources")
            
            if not amr_genes['Isolation_source'].isna().all():
                source_counts = amr_genes['Isolation_source'].value_counts().head(10)
                
                fig = px.pie(
                    values=source_counts.values,
                    names=source_counts.index,
                    title="Top 10 Isolation Sources"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with tab4:
            st.subheader("🔍 AMR Gene Browser")
            
            # Filters
            col1, col2 = st.columns(2)
            
            with col1:
                selected_gene = st.selectbox(
                    "Select AMR Gene",
                    sorted(amr_genes['Gene'].unique())
                )
            
            with col2:
                if not amr_genes['Location'].isna().all():
                    selected_location = st.selectbox(
                        "Filter by Location",
                        ['All'] + sorted(amr_genes['Location'].dropna().unique().tolist())
                    )
            
            # Filter data
            filtered_data = amr_genes[amr_genes['Gene'] == selected_gene]
            
            if 'selected_location' in locals() and selected_location != 'All':
                filtered_data = filtered_data[filtered_data['Location'] == selected_location]
            
            st.write(f"**{selected_gene}** found in **{len(filtered_data)}** isolates")
            
            # Show isolates with this gene
            st.dataframe(
                filtered_data[['Isolate', 'Strain', 'Serovar', 'Location', 'Isolation_source', 'Status']],
                use_container_width=True,
                height=400
            )
        
        with tab5:
            st.subheader("📋 Complete AMR Gene Data")
            
            st.dataframe(amr_genes, use_container_width=True, height=400)
            
            # Download
            csv = amr_genes.to_csv(index=False)
            st.download_button(
                "📥 Download AMR Gene Data (CSV)",
                csv,
                "salmonella_amr_genes.csv",
                "text/csv",
                use_container_width=True
            )
    
    except FileNotFoundError as e:
        st.error(f"❌ Genomic data not found: {e}")
        st.info("Run the data extraction script first: `python << 'EOF' ... EOF`")

if __name__ == "__main__":
    show_genomic_page()
