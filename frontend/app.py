import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from datetime import datetime, date
import numpy as np

# Set page config
st.set_page_config(
    page_title="Vehicle Dashboard",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for investor-friendly styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
        margin-bottom: 1rem;
    }
    .sidebar .sidebar-content {
        background-color: #f0f2f6;
    }
    .stSelectbox > div > div > select {
        background-color: white;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    """Load and process vehicle data from CSV files"""
    try:
        # Load CSV files
        two_wheeler_path = os.path.join('..', 'backend', 'TWO_WHEELER.csv')
        three_wheeler_path = os.path.join('..', 'backend', 'THREE_WHEELER.csv')
        four_wheeler_path = os.path.join('..', 'backend', 'FOUR_WHEELER.csv')
        
        # Read CSV files
        two_wheeler_df = pd.read_csv(two_wheeler_path)
        three_wheeler_df = pd.read_csv(three_wheeler_path)
        four_wheeler_df = pd.read_csv(four_wheeler_path)
        
        # Clean column names
        two_wheeler_df.columns = two_wheeler_df.columns.str.strip()
        three_wheeler_df.columns = three_wheeler_df.columns.str.strip()
        four_wheeler_df.columns = four_wheeler_df.columns.str.strip()
        
        # Process two-wheeler data
        two_wheeler_df['Vehicle_Type'] = 'Two Wheeler'
        two_wheeler_df['Total_Vehicles'] = two_wheeler_df['Vehicle Category Group_TWO WHEELER_TOTAL']
        two_wheeler_df['Manufacturer'] = two_wheeler_df['Maker_Maker_Maker']
        two_wheeler_df['Year'] = two_wheeler_df['year']
        
        # Process three-wheeler data
        three_wheeler_df['Vehicle_Type'] = 'Three Wheeler'
        three_wheeler_df['Total_Vehicles'] = three_wheeler_df['Vehicle Category Group_THREE WHEELER_TOTAL']
        three_wheeler_df['Manufacturer'] = three_wheeler_df['Maker_Maker_Maker']
        three_wheeler_df['Year'] = three_wheeler_df['year']
        
        # Process four-wheeler data
        four_wheeler_df['Vehicle_Type'] = 'Four Wheeler'
        four_wheeler_df['Total_Vehicles'] = four_wheeler_df['Vehicle Category Group_FOUR WHEELER_TOTAL']
        four_wheeler_df['Manufacturer'] = four_wheeler_df['Maker_Maker_Maker']
        four_wheeler_df['Year'] = four_wheeler_df['year']
        
        return two_wheeler_df, three_wheeler_df, four_wheeler_df
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None, None, None

def create_manufacturer_chart(df, selected_manufacturers, selected_year, chart_type="bar"):
    """Create charts for selected manufacturers and year"""
    if not selected_manufacturers:
        return None
    
    # Filter by manufacturers and year
    filtered_df = df[(df['Manufacturer'].isin(selected_manufacturers)) & (df['Year'] == selected_year)]
    
    if filtered_df.empty:
        return None
    
    if chart_type == "bar":
        fig = px.bar(
            filtered_df, 
            x='Manufacturer', 
            y='Total_Vehicles',
            title=f"Vehicle Production by Manufacturer ({selected_year})",
            color='Manufacturer',
            text='Total_Vehicles'
        )
        fig.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
        fig.update_layout(showlegend=False, xaxis_tickangle=-45)
    else:
        fig = px.line(
            filtered_df, 
            x='Manufacturer', 
            y='Total_Vehicles',
            title=f"Vehicle Production Trend ({selected_year})",
            markers=True
        )
    
    fig.update_layout(
        height=500,
        xaxis_title="Manufacturer",
        yaxis_title="Total Vehicles",
        font=dict(size=12)
    )
    
    return fig

def create_summary_metrics(df, selected_manufacturers, selected_year):
    """Create summary metrics for selected manufacturers and year"""
    # Filter by year first
    year_filtered_df = df[df['Year'] == selected_year]
    
    if not selected_manufacturers:
        total_vehicles = year_filtered_df['Total_Vehicles'].sum()
        total_manufacturers = year_filtered_df['Manufacturer'].nunique()
        avg_production = year_filtered_df['Total_Vehicles'].mean()
    else:
        filtered_df = year_filtered_df[year_filtered_df['Manufacturer'].isin(selected_manufacturers)]
        total_vehicles = filtered_df['Total_Vehicles'].sum()
        total_manufacturers = len(selected_manufacturers)
        avg_production = filtered_df['Total_Vehicles'].mean() if not filtered_df.empty else 0
    
    return total_vehicles, total_manufacturers, avg_production

def main():
    st.markdown('<h1 class="main-header">🚗 Vehicle Production Dashboard</h1>', unsafe_allow_html=True)
    
    # Load data
    two_wheeler_df, three_wheeler_df, four_wheeler_df = load_data()
    
    if two_wheeler_df is None:
        st.error("Failed to load data. Please check if CSV files exist in the backend directory.")
        return
    
    # Sidebar for navigation
    st.sidebar.title("Dashboard Navigation")
    dashboard_type = st.sidebar.selectbox(
        "Select Dashboard",
        ["Overview", "Two Wheeler", "Three Wheeler", "Four Wheeler", "Combined Analysis"]
    )
    
    # Year selector
    st.sidebar.subheader("Year Selection")
    available_years = [2021, 2022, 2023, 2024]
    selected_year = st.sidebar.selectbox("Select Year", available_years, index=3)
    
    # Chart type selector
    chart_type = st.sidebar.selectbox("Chart Type", ["bar", "line"], index=0)
    
    if dashboard_type == "Overview":
        st.header(f"📊 Dashboard Overview ({selected_year})")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            total_two = two_wheeler_df[two_wheeler_df['Year'] == selected_year]['Total_Vehicles'].sum()
            st.metric("Two Wheeler Total", f"{total_two:,}")
        
        with col2:
            total_three = three_wheeler_df[three_wheeler_df['Year'] == selected_year]['Total_Vehicles'].sum()
            st.metric("Three Wheeler Total", f"{total_three:,}")
        
        with col3:
            total_four = four_wheeler_df[four_wheeler_df['Year'] == selected_year]['Total_Vehicles'].sum()
            st.metric("Four Wheeler Total", f"{total_four:,}")
        
        # Combined overview chart
        overview_data = {
            'Vehicle Type': ['Two Wheeler', 'Three Wheeler', 'Four Wheeler'],
            'Total Vehicles': [total_two, total_three, total_four]
        }
        overview_df = pd.DataFrame(overview_data)
        
        fig = px.pie(overview_df, values='Total Vehicles', names='Vehicle Type', 
                     title="Vehicle Distribution by Type")
        st.plotly_chart(fig, use_container_width=True)
        
        # Year-on-Year Growth Analysis
        st.subheader("Year-on-Year Growth Trends")
        
        # Prepare data for growth analysis
        years = [2021, 2022, 2023, 2024]
        growth_data = []
        
        for df, vehicle_type in [(two_wheeler_df, 'Two Wheeler'), 
                                (three_wheeler_df, 'Three Wheeler'), 
                                (four_wheeler_df, 'Four Wheeler')]:
            yearly_totals = []
            for year in years:
                yearly_total = df[df['Year'] == year]['Total_Vehicles'].sum()
                yearly_totals.append(yearly_total)
            
            # Calculate growth percentages
            growth_percentages = ["-"]
            for i in range(1, len(yearly_totals)):
                if yearly_totals[i-1] == 0:  # Avoid division by zero
                    growth_percentages.append("-")
                else:
                    growth = ((yearly_totals[i] - yearly_totals[i-1]) / yearly_totals[i-1]) * 100
                    growth_percentages.append(f"{growth:.2f}%")
            
            growth_data.append({
                'Vehicle Type': vehicle_type,
                '2021': f"{yearly_totals[0]:,}",
                '2022': f"{yearly_totals[1]:,}",
                '2023': f"{yearly_totals[2]:,}",
                '2024': f"{yearly_totals[3]:,}",
                'Growth (21-22)': growth_percentages[1],
                'Growth (22-23)': growth_percentages[2],
                'Growth (23-24)': growth_percentages[3]
            })
        
        # Create and display growth table
        growth_df = pd.DataFrame(growth_data)
        st.dataframe(growth_df, use_container_width=True)
        
        # Line chart showing production trends
        trend_data = []
        for df, vehicle_type in [(two_wheeler_df, 'Two Wheeler'), 
                                (three_wheeler_df, 'Three Wheeler'), 
                                (four_wheeler_df, 'Four Wheeler')]:
            for year in years:
                yearly_total = df[df['Year'] == year]['Total_Vehicles'].sum()
                trend_data.append({'Year': year, 'Total Vehicles': yearly_total, 'Vehicle Type': vehicle_type})
        
        trend_df = pd.DataFrame(trend_data)
        fig_trend = px.line(trend_df, x='Year', y='Total Vehicles', color='Vehicle Type', 
                           title="Production Trends (2021-2024)", markers=True)
        st.plotly_chart(fig_trend, use_container_width=True)
        
    elif dashboard_type == "Two Wheeler":
        st.header(f"🏍️ Two Wheeler Dashboard ({selected_year})")
        
        # Filter data by year first
        year_filtered_df = two_wheeler_df[two_wheeler_df['Year'] == selected_year]
        
        # Manufacturer selection
        manufacturers = sorted(year_filtered_df['Manufacturer'].unique())
        selected_manufacturers = st.multiselect(
            "Select Manufacturers",
            manufacturers,
            default=manufacturers[:5] if len(manufacturers) >= 5 else manufacturers  # Default to top 5
        )
        
        if selected_manufacturers:
            # Summary metrics
            total_vehicles, total_manufacturers, avg_production = create_summary_metrics(
                two_wheeler_df, selected_manufacturers, selected_year
            )
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Vehicles", f"{total_vehicles:,}")
            with col2:
                st.metric("Selected Manufacturers", total_manufacturers)
            with col3:
                st.metric("Average Production", f"{avg_production:,.0f}")
            
            # Main chart
            fig = create_manufacturer_chart(two_wheeler_df, selected_manufacturers, selected_year, chart_type)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Top performers table
            st.subheader("Top Performers")
            filtered_df = year_filtered_df[year_filtered_df['Manufacturer'].isin(selected_manufacturers)]
            top_performers = filtered_df.nlargest(10, 'Total_Vehicles')[['Manufacturer', 'Total_Vehicles']]
            st.dataframe(top_performers, use_container_width=True)
        
    elif dashboard_type == "Three Wheeler":
        st.header(f"🛺 Three Wheeler Dashboard ({selected_year})")
        
        # Filter data by year first
        year_filtered_df = three_wheeler_df[three_wheeler_df['Year'] == selected_year]
        
        # Manufacturer selection
        manufacturers = sorted(year_filtered_df['Manufacturer'].unique())
        selected_manufacturers = st.multiselect(
            "Select Manufacturers",
            manufacturers,
            default=manufacturers[:5] if len(manufacturers) >= 5 else manufacturers
        )
        
        if selected_manufacturers:
            # Summary metrics
            total_vehicles, total_manufacturers, avg_production = create_summary_metrics(
                three_wheeler_df, selected_manufacturers, selected_year
            )
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Vehicles", f"{total_vehicles:,}")
            with col2:
                st.metric("Selected Manufacturers", total_manufacturers)
            with col3:
                st.metric("Average Production", f"{avg_production:,.0f}")
            
            # Main chart
            fig = create_manufacturer_chart(three_wheeler_df, selected_manufacturers, selected_year, chart_type)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Top performers table
            st.subheader("Top Performers")
            filtered_df = year_filtered_df[year_filtered_df['Manufacturer'].isin(selected_manufacturers)]
            top_performers = filtered_df.nlargest(10, 'Total_Vehicles')[['Manufacturer', 'Total_Vehicles']]
            st.dataframe(top_performers, use_container_width=True)
    
    elif dashboard_type == "Four Wheeler":
        st.header(f"🚗 Four Wheeler Dashboard ({selected_year})")
        
        # Filter data by year first
        year_filtered_df = four_wheeler_df[four_wheeler_df['Year'] == selected_year]
        
        # Manufacturer selection
        manufacturers = sorted(year_filtered_df['Manufacturer'].unique())
        selected_manufacturers = st.multiselect(
            "Select Manufacturers",
            manufacturers,
            default=manufacturers[:5] if len(manufacturers) >= 5 else manufacturers
        )
        
        if selected_manufacturers:
            # Summary metrics
            total_vehicles, total_manufacturers, avg_production = create_summary_metrics(
                four_wheeler_df, selected_manufacturers, selected_year
            )
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Vehicles", f"{total_vehicles:,}")
            with col2:
                st.metric("Selected Manufacturers", total_manufacturers)
            with col3:
                st.metric("Average Production", f"{avg_production:,.0f}")
            
            # Main chart
            fig = create_manufacturer_chart(four_wheeler_df, selected_manufacturers, selected_year, chart_type)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Top performers table
            st.subheader("Top Performers")
            filtered_df = year_filtered_df[year_filtered_df['Manufacturer'].isin(selected_manufacturers)]
            top_performers = filtered_df.nlargest(10, 'Total_Vehicles')[['Manufacturer', 'Total_Vehicles']]
            st.dataframe(top_performers, use_container_width=True)
    
    elif dashboard_type == "Combined Analysis":
        st.header(f"📈 Combined Vehicle Analysis ({selected_year})")
        
        # Filter all data by selected year first
        two_wheeler_year = two_wheeler_df[two_wheeler_df['Year'] == selected_year]
        three_wheeler_year = three_wheeler_df[three_wheeler_df['Year'] == selected_year]
        four_wheeler_year = four_wheeler_df[four_wheeler_df['Year'] == selected_year]
        
        # Combine all data
        all_data = []
        
        # Add data from each vehicle type (using year-filtered data)
        for df, vehicle_type in [(two_wheeler_year, 'Two Wheeler'), 
                                (three_wheeler_year, 'Three Wheeler'), 
                                (four_wheeler_year, 'Four Wheeler')]:
            df_copy = df.copy()
            df_copy['Vehicle_Type'] = vehicle_type
            all_data.append(df_copy[['Manufacturer', 'Total_Vehicles', 'Vehicle_Type']])
        
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # Overall metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            total_all = combined_df['Total_Vehicles'].sum()
            st.metric("Total All Vehicles", f"{total_all:,}")
        with col2:
            total_manufacturers = combined_df['Manufacturer'].nunique()
            st.metric("Total Manufacturers", total_manufacturers)
        with col3:
            avg_all = combined_df['Total_Vehicles'].mean()
            st.metric("Average Production", f"{avg_all:,.0f}")
        with col4:
            max_producer = combined_df.loc[combined_df['Total_Vehicles'].idxmax(), 'Manufacturer']
            st.metric("Top Producer", max_producer)
        
        # Vehicle type comparison
        vehicle_summary = combined_df.groupby('Vehicle_Type')['Total_Vehicles'].sum().reset_index()
        fig1 = px.bar(vehicle_summary, x='Vehicle_Type', y='Total_Vehicles',
                     title="Total Production by Vehicle Type",
                     color='Vehicle_Type')
        st.plotly_chart(fig1, use_container_width=True)
        
        # Top manufacturers across all categories
        st.subheader("Top Manufacturers Across All Categories")
        top_all = combined_df.nlargest(15, 'Total_Vehicles')
        fig2 = px.bar(top_all, x='Manufacturer', y='Total_Vehicles', 
                     color='Vehicle_Type',
                     title="Top 15 Manufacturers Across All Vehicle Types")
        fig2.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig2, use_container_width=True)
        
        # Market share analysis
        st.subheader("Market Share Analysis")
        market_share = combined_df.groupby('Vehicle_Type')['Total_Vehicles'].sum()
        fig3 = px.pie(values=market_share.values, names=market_share.index,
                     title="Market Share by Vehicle Type")
        st.plotly_chart(fig3, use_container_width=True)

if __name__ == "__main__":
    main()