# Add these features to your dashboard:

# 1. Resistance Trends Over Time
def show_temporal_trends(data):
    import plotly.express as px
    
    yearly_resistance = data.groupby(['year', 'antibiotic'])['resistance_percent'].mean().reset_index()
    
    fig = px.line(
        yearly_resistance,
        x='year',
        y='resistance_percent',
        color='antibiotic',
        title="Antibiotic Resistance Trends (2003-2024)"
    )
    
    return fig

# 2. Geographic Heatmap
def show_geographic_heatmap(data):
    import plotly.express as px
    
    city_resistance = data.groupby(['city', 'antibiotic'])['resistance_percent'].mean().reset_index()
    
    fig = px.density_heatmap(
        city_resistance,
        x='antibiotic',
        y='city',
        z='resistance_percent',
        title="Resistance by City and Antibiotic"
    )
    
    return fig

# 3. Antibiogram Generator
def generate_antibiogram(data, hospital):
    """Generate hospital-specific antibiogram"""
    
    hospital_data = data[data['site'].str.contains(hospital, na=False)]
    
    antibiogram = hospital_data.groupby('antibiotic')['resistance_percent'].agg(['mean', 'count']).reset_index()
    antibiogram.columns = ['Antibiotic', 'Resistance %', 'Sample Count']
    antibiogram = antibiogram.sort_values('Resistance %', ascending=False)
    
    return antibiogram

# 4. Batch Prediction
def batch_predict(model, encoders, patient_df):
    """Predict for multiple patients at once"""
    
    predictions = []
    
    for idx, row in patient_df.iterrows():
        # Encode
        X = prepare_input(row, encoders)
        
        # Predict
        prob = model.predict_proba(X)[0]
        
        predictions.append({
            'patient_id': row['patient_id'],
            'antibiotic': row['antibiotic'],
            'resistance_prob': prob[1] * 100,
            'recommendation': 'AVOID' if prob[1] > 0.7 else 'CAUTION' if prob[1] > 0.5 else 'OK'
        })
    
    return pd.DataFrame(predictions)

