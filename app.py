import streamlit as st
import pandas as pd
import geopandas as gpd
import folium
from streamlit_folium import st_folium
import json

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Energy Garden Dashboard",
    page_icon="🌱",
    layout="wide"
)

# --- DATA LOADING & CACHING ---
# Use Streamlit's caching to avoid reloading data on every interaction
@st.cache_data
def load_data():
    # 1. GARDEN DATA (from original app)
    garden_data = {
        'Garden Name': ['Acton Central', 'Brockley', 'Caledonian Road & Barnsbury'],
        'Latitude': [51.508602, 51.464459, 51.540130],
        'Longitude': [-0.263004, -0.037497, -0.211053],
        'Volunteer Hours': [130, 90, 105],
        'Plants Grown': [260, 190, 210],
        'Lead Volunteer': ['Grace Miller', 'Henry Moore', 'Ivy King'],
        'LSOA Code': ['E01000010', 'E01000020', 'E01000030'] # Link to LSOA
    }
    gardens_df = pd.DataFrame(garden_data)

    # 2. LSOA & SOCIO-ECONOMIC DATA (New)
    # In a real app, you would load these from files:
    # lsoas_gdf = gpd.read_file("path/to/LSOA_2021_London.geojson")
    # imd_df = pd.read_csv("path/to/imd_data.csv")
    
    # For this example, we'll create sample data.
    socio_economic_data = {
        'LSOA Code': ['E01000010', 'E01000020', 'E01000030'],
        'IMD Score': [25.5, 35.1, 19.8],
        'Population': [1700, 1950, 1650]
    }
    socio_df = pd.DataFrame(socio_economic_data)
    
    # We'll also need a sample GeoJSON for the LSOA boundaries.
    # This is a simplified representation. Your actual file will be much larger.
    sample_geojson = {
      "type": "FeatureCollection",
      "features": [
        {"type": "Feature", "properties": {"LSOA21CD": "E01000010"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.27, 51.50], [-0.26, 51.50], [-0.26, 51.51], [-0.27, 51.51], [-0.27, 51.50]]]}},
        {"type": "Feature", "properties": {"LSOA21CD": "E01000020"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.04, 51.46], [-0.03, 51.46], [-0.03, 51.47], [-0.04, 51.47], [-0.04, 51.46]]]}},
        {"type": "Feature", "properties": {"LSOA21CD": "E01000030"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.22, 51.53], [-0.21, 51.53], [-0.21, 51.54], [-0.22, 51.54], [-0.22, 51.53]]]}}
      ]
    }
    lsoas_gdf = gpd.GeoDataFrame.from_features(sample_geojson['features'], crs="EPSG:4326")
    
    # Merge socio-economic data onto the GeoDataFrame
    lsoas_gdf = lsoas_gdf.merge(socio_df, left_on='LSOA21CD', right_on='LSOA Code', how='left')

    return gardens_df, lsoas_gdf

gardens_df, lsoas_gdf = load_data()


# --- UI LAYOUT ---
st.title("🌱 Energy Garden - Community Dashboard")
st.markdown("An interactive dashboard to explore garden locations and their community impact.")

# Create tabs
tab1, tab2 = st.tabs(["Garden Details", "Socio-Economic Overview"])

# --- TAB 1: GARDEN DETAILS ---
with tab1:
    col1, col2 = st.columns([3, 2])

    with col1:
        st.header("Garden Locations")
        m_details = folium.Map(location=[51.5074, -0.1278], zoom_start=11)
        for idx, row in gardens_df.iterrows():
            folium.Marker(
                location=[row['Latitude'], row['Longitude']],
                tooltip=row['Garden Name'],
                popup=f"<strong>{row['Garden Name']}</strong>",
                icon=folium.Icon(color='green', icon='leaf')
            ).add_to(m_details)
        map_data = st_folium(m_details, width=700, height=500)

    with col2:
        st.header("Garden Statistics")
        if map_data and map_data['last_object_clicked_tooltip']:
            name = map_data['last_object_clicked_tooltip']
            data = gardens_df[gardens_df['Garden Name'] == name].iloc[0]
            st.subheader(f"🌿 {data['Garden Name']}")
            st.metric(label="Total Volunteer Hours", value=f"{data['Volunteer Hours']} hours")
            st.metric(label="Plants Grown", value=data['Plants Grown'])
            st.markdown(f"**Lead Volunteer:** {data['Lead Volunteer']}")
            
            # You could add charts here too
            st.write("---")
            st.write("Monthly Volunteer Hours (Sample Chart):")
            # Create some sample data for a chart
            chart_data = pd.DataFrame(
                {
                    "Month": ["May", "June", "July", "August"],
                    "Hours": [data['Volunteer Hours'] * 0.2, 
                              data['Volunteer Hours'] * 0.3, 
                              data['Volunteer Hours'] * 0.35, 
                              data['Volunteer Hours'] * 0.15],
                }
            )
            st.bar_chart(chart_data, x="Month", y="Hours")
        else:
            st.info("Click a garden on the map to see its details.")

# --- TAB 2: SOCIO-ECONOMIC OVERVIEW ---
with tab2:
    st.header("Community Context Map")
    st.markdown("Visualize gardens in the context of London's socio-economic landscape.")
    
    # Let user select the metric to display
    metric_to_display = st.selectbox(
        'Select a metric to visualize:',
        ('IMD Score', 'Population')
    )
    
    # Create the choropleth map
    m_overview = folium.Map(location=[51.5074, -0.1278], zoom_start=11)

    folium.Choropleth(
        geo_data=lsoas_gdf,
        name='choropleth',
        data=lsoas_gdf,
        columns=['LSOA Code', metric_to_display],
        key_on='feature.properties.LSOA21CD',
        fill_color='YlOrRd' if metric_to_display == 'IMD Score' else 'BuPu',
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name=f'{metric_to_display} (Higher is darker)'
    ).add_to(m_overview)

    # Add garden markers on top
    for idx, row in gardens_df.iterrows():
        folium.Marker(
            location=[row['Latitude'], row['Longitude']],
            tooltip=row['Garden Name'],
            icon=folium.Icon(color='green', icon='leaf', prefix='fa')
        ).add_to(m_overview)

    st_folium(m_overview, width=1000, height=600)
    