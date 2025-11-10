"""
TRAFFIX Streamlit POC Application

Interactive dashboard for traffic analysis and reporting.
"""

import streamlit as st
import asyncio
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import folium
from streamlit_folium import st_folium
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from workflows.graph import create_workflow
from data.queries import TrafficQueries
from data.db_connection import initialize_database
from utils.config_loader import get_config


# Page configuration
st.set_page_config(
    page_title="TRAFFIX - Traffic Insight Agent",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stMetric {
        background-color: #F3F4F6;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .report-card {
        background-color: #FFFFFF;
        padding: 2rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_workflow():
    """Get cached workflow instance."""
    return create_workflow()


@st.cache_resource
def get_traffic_queries():
    """Get cached traffic queries instance."""
    return TrafficQueries()


async def run_analysis(query: str, mode: str, region: str, time_range: dict):
    """Run traffic analysis workflow."""
    workflow = get_workflow()
    result = await workflow.run(
        query=query,
        mode=mode,
        region=region,
        time_range=time_range
    )
    return result


def display_report(report: dict):
    """Display generated report."""
    if not report:
        st.warning("No report generated")
        return
        
    if report.get("error"):
        st.error(f"Error: {report.get('content', 'Unknown error')}")
        return
        
    # Title
    st.markdown(f"### {report.get('title', 'Traffic Analysis Report')}")
    
    # Summary (if available)
    if "summary" in report:
        st.info(report["summary"])
        
    # Main content
    if "content" in report:
        st.markdown(report["content"])
        
    # Sections (for deep reports)
    if "sections" in report:
        for section_name, section_content in report["sections"].items():
            with st.expander(section_name, expanded=True):
                st.markdown(section_content)
                
    # Key Insights
    if "key_insights" in report and report["key_insights"]:
        st.markdown("#### 🔑 Key Insights")
        for insight in report["key_insights"]:
            st.markdown(f"- {insight}")
            
    # Recommendations
    if "recommendations" in report and report["recommendations"]:
        st.markdown("#### 💡 Recommendations")
        for rec in report["recommendations"]:
            st.markdown(f"- {rec}")


def display_metrics(evaluation_metrics: dict):
    """Display evaluation metrics."""
    if not evaluation_metrics:
        return
        
    st.markdown("### 📊 Quality Metrics")
    
    metrics = evaluation_metrics.get("metrics", {})
    overall = evaluation_metrics.get("overall_score", 0)
    
    # Display overall score prominently
    col1, col2, col3 = st.columns(3)
    with col2:
        st.metric("Overall Quality Score", f"{overall:.2%}")
        
    # Individual metrics
    if metrics:
        cols = st.columns(len(metrics))
        for col, (metric_name, score) in zip(cols, metrics.items()):
            with col:
                st.metric(
                    metric_name.replace("_", " ").title(),
                    f"{score:.2%}"
                )
                
    # Strengths and weaknesses
    col1, col2 = st.columns(2)
    
    with col1:
        strengths = evaluation_metrics.get("strengths", [])
        if strengths:
            st.markdown("**Strengths:**")
            for s in strengths:
                st.markdown(f"✅ {s}")
                
    with col2:
        weaknesses = evaluation_metrics.get("weaknesses", [])
        if weaknesses:
            st.markdown("**Areas for Improvement:**")
            for w in weaknesses:
                st.markdown(f"⚠️ {w}")


def create_traffic_map(events: list, region: str):
    """Create interactive map with traffic events."""
    config = get_config()
    map_config = config.get("visualization", {}).get("map", {})
    
    # Get center coordinates for region
    region_code = "dc" if "Columbia" in region else "va"
    center = map_config.get("center", {}).get(region_code, {"lat": 38.9, "lon": -77.0})
    
    # Create map
    m = folium.Map(
        location=[center["lat"], center["lon"]],
        zoom_start=map_config.get("default_zoom", 10),
        tiles="OpenStreetMap"
    )
    
    # Add event markers
    colors = map_config.get("incident_colors", {})
    
    for event in events[:100]:  # Limit to 100 for performance
        lat = event.get("latitude")
        lon = event.get("longitude")
        
        if lat and lon:
            event_type = event.get("event_details_level_1", "other")
            color = colors.get(event_type.lower(), colors.get("other", "gray"))
            
            popup_text = f"""
            <b>{event.get('event_details_level_1', 'Unknown')}</b><br>
            Road: {event.get('road', 'N/A')}<br>
            Start: {event.get('start_time', 'N/A')}<br>
            Duration: {event.get('overall_event_time', 'N/A')} min
            """
            
            folium.CircleMarker(
                location=[lat, lon],
                radius=5,
                popup=folium.Popup(popup_text, max_width=300),
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.6
            ).add_to(m)
            
    return m


def create_hourly_chart(trips_data: list):
    """Create hourly traffic metrics chart."""
    if not trips_data:
        return None
        
    df = pd.DataFrame(trips_data)
    
    fig = go.Figure()
    
    # Actual vs Forecast
    fig.add_trace(go.Scatter(
        x=df["hour"],
        y=df["total_car_travel_actual"],
        mode="lines+markers",
        name="Actual",
        line=dict(color="blue", width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=df["hour"],
        y=df["total_car_travel_forecast"],
        mode="lines+markers",
        name="Forecast",
        line=dict(color="orange", width=2, dash="dash")
    ))
    
    fig.update_layout(
        title="Hourly Traffic Volume",
        xaxis_title="Hour of Day",
        yaxis_title="Total Car Travel",
        hovermode="x unified",
        height=400
    )
    
    return fig


def create_reliability_chart(trips_data: list):
    """Create reliability and efficiency chart."""
    if not trips_data:
        return None
        
    df = pd.DataFrame(trips_data)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df["hour"],
        y=df["network_reliability"],
        mode="lines+markers",
        name="Reliability",
        yaxis="y",
        line=dict(color="green", width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=df["hour"],
        y=df["network_efficiency"],
        mode="lines+markers",
        name="Efficiency",
        yaxis="y2",
        line=dict(color="purple", width=2)
    ))
    
    fig.update_layout(
        title="Network Reliability & Efficiency",
        xaxis_title="Hour of Day",
        yaxis=dict(title="Reliability", side="left"),
        yaxis2=dict(title="Efficiency", side="right", overlaying="y"),
        hovermode="x unified",
        height=400
    )
    
    return fig


def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<p class="main-header">🚦 TRAFFIX</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #6B7280; font-size: 1.2rem;">The Traffic Insight Agent for DC & Virginia</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("## ⚙️ Configuration")
        
        # Region selection
        region = st.selectbox(
            "Region",
            ["Virginia", "District of Columbia"],
            index=0
        )
        
        # Mode selection
        mode = st.selectbox(
            "Report Mode",
            ["quick", "deep", "pdf_reader"],
            format_func=lambda x: x.title(),
            index=0
        )
        
        # Time range
        st.markdown("### 📅 Time Range")
        date = st.date_input(
            "Date",
            value=datetime.now().date() - timedelta(days=1)
        )
        
        hour_range = st.slider(
            "Hour Range",
            min_value=0,
            max_value=23,
            value=(16, 20),
            format="%d:00"
        )
        
        st.markdown("---")
        st.markdown("### 📖 About")
        st.info(
            "TRAFFIX combines structured data (Postgres), "
            "unstructured data (Tavily API), and multi-agent reasoning "
            "to explain WHY traffic patterns change."
        )
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["🤖 Ask TRAFFIX", "📈 Dashboard", "🗺️ Map View"])
    
    with tab1:
        st.markdown("## Ask TRAFFIX")
        st.markdown("Get AI-powered insights about traffic patterns and congestion.")
        
        # Query input
        query = st.text_area(
            "Your Question",
            placeholder="Why was traffic worse on I-395 yesterday evening?",
            height=100
        )
        
        # Generate button
        if st.button("Generate Report", type="primary", use_container_width=True):
            if not query:
                st.warning("Please enter a question")
            else:
                with st.spinner("Analyzing traffic data..."):
                    # Create time range
                    start_time = datetime.combine(date, datetime.min.time()).replace(hour=hour_range[0])
                    end_time = datetime.combine(date, datetime.min.time()).replace(hour=hour_range[1])
                    time_range = {"start": start_time, "end": end_time}
                    
                    # Run analysis
                    try:
                        result = asyncio.run(run_analysis(query, mode, region, time_range))
                        
                        # Store in session state
                        st.session_state["last_result"] = result
                        
                        # Display report
                        st.markdown("---")
                        report = result.get("final_report") or result.get("edited_report") or result.get("generated_report")
                        
                        if report:
                            display_report(report)
                            
                            # Download button
                            st.download_button(
                                "📥 Download Report",
                                data=str(report),
                                file_name=f"traffix_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                                mime="text/plain"
                            )
                        
                        # Display metrics
                        if mode == "deep":
                            metrics = result.get("evaluation_metrics")
                            if metrics:
                                st.markdown("---")
                                display_metrics(metrics)
                        
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
        
        # Display previous result if available
        if "last_result" in st.session_state and not query:
            st.markdown("### Previous Report")
            result = st.session_state["last_result"]
            report = result.get("final_report") or result.get("edited_report") or result.get("generated_report")
            if report:
                display_report(report)
    
    with tab2:
        st.markdown("## Traffic Dashboard")
        
        # Fetch data
        with st.spinner("Loading dashboard data..."):
            try:
                asyncio.run(initialize_database())
                queries = get_traffic_queries()
                
                # Get hourly metrics
                trips = asyncio.run(queries.get_hourly_metrics(region, date))
                
                if trips:
                    # Summary metrics
                    st.markdown("### Key Metrics")
                    df_trips = pd.DataFrame(trips)
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        total_travel = df_trips["total_car_travel_actual"].sum()
                        st.metric("Total Travel", f"{total_travel:,.0f}")
                    with col2:
                        avg_reliability = df_trips["network_reliability"].mean()
                        st.metric("Avg Reliability", f"{avg_reliability:.2f}")
                    with col3:
                        avg_efficiency = df_trips["network_efficiency"].mean()
                        st.metric("Avg Efficiency", f"{avg_efficiency:.2f}")
                    with col4:
                        total_events = df_trips["events_in_hour"].sum()
                        st.metric("Total Events", f"{total_events:,.0f}")
                    
                    st.markdown("---")
                    
                    # Charts
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        fig1 = create_hourly_chart(trips)
                        if fig1:
                            st.plotly_chart(fig1, use_container_width=True)
                            
                    with col2:
                        fig2 = create_reliability_chart(trips)
                        if fig2:
                            st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("No trip data available for selected date")
                    
            except Exception as e:
                st.error(f"Error loading dashboard: {str(e)}")
    
    with tab3:
        st.markdown("## Traffic Events Map")
        
        # Fetch events
        with st.spinner("Loading map data..."):
            try:
                asyncio.run(initialize_database())
                queries = get_traffic_queries()
                
                start_time = datetime.combine(date, datetime.min.time()).replace(hour=hour_range[0])
                end_time = datetime.combine(date, datetime.min.time()).replace(hour=hour_range[1])
                
                events = asyncio.run(queries.get_events_by_region(
                    region=region,
                    start_time=start_time,
                    end_time=end_time,
                    limit=500
                ))
                
                if events:
                    st.info(f"Showing {len(events)} events")
                    
                    # Create and display map
                    traffic_map = create_traffic_map(events, region)
                    st_folium(traffic_map, width=1200, height=600)
                    
                    # Event statistics
                    st.markdown("### Event Statistics")
                    df_events = pd.DataFrame(events)
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        event_counts = df_events["event_details_level_1"].value_counts()
                        fig = px.pie(
                            values=event_counts.values,
                            names=event_counts.index,
                            title="Events by Type"
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        
                    with col2:
                        st.markdown("**Top 10 Event Locations:**")
                        top_roads = df_events["road"].value_counts().head(10)
                        for road, count in top_roads.items():
                            st.markdown(f"- {road}: {count} events")
                else:
                    st.info("No events found for selected time range")
                    
            except Exception as e:
                st.error(f"Error loading map: {str(e)}")


if __name__ == "__main__":
    main()

