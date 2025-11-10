"""
TRAFFIX Streamlit POC Application - Enhanced Version

Interactive dashboard for traffic analysis and reporting with:
- "All" region support
- Quantitative metrics dashboard
- Date range filters (MTD, QTD, YTD, Custom)
- Detail levels (Executive, Manager, Analyst)
- POC date constraints (Oct 19 - Nov 2, 2025)
"""

import streamlit as st
import asyncio
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, date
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
from utils.date_ranges import (
    get_date_range_by_type,
    DATE_RANGE_OPTIONS,
    get_poc_constraints
)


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
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        padding: 1.5rem;
        border-radius: 0.75rem;
        border: 2px solid #E2E8F0;
        text-align: center;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1E40AF;
    }
    .metric-label {
        font-size: 0.875rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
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


async def run_analysis(query: str, mode: str, region: str, time_range: dict, detail_level: str = "manager"):
    """Run traffic analysis workflow with detail level."""
    workflow = get_workflow()
    result = await workflow.run(
        query=query,
        mode=mode,
        region=region,
        time_range=time_range
    )
    # Add detail_level to state for Writer agent
    result["detail_level"] = detail_level
    return result


async def get_dashboard_metrics_data(region: str, date_range: dict):
    """Get metrics for dashboard cards."""
    queries = get_traffic_queries()
    await initialize_database()
    
    metrics = await queries.get_dashboard_metrics(
        region=region,
        start_time=date_range["start"],
        end_time=date_range["end"]
    )
    return metrics


def display_metrics_dashboard(metrics: dict):
    """Display quantitative metrics dashboard cards."""
    st.markdown("### 📊 Key Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Total Trips</div>
            <div class="metric-value">{:,.0f}</div>
        </div>
        """.format(metrics.get("total_trips", 0)), unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Network Reliability</div>
            <div class="metric-value">{:.1%}</div>
        </div>
        """.format(metrics.get("avg_reliability", 0) / 100 if metrics.get("avg_reliability", 0) > 1 else metrics.get("avg_reliability", 0)), unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Network Efficiency</div>
            <div class="metric-value">{:.1%}</div>
        </div>
        """.format(metrics.get("avg_efficiency", 0) / 100 if metrics.get("avg_efficiency", 0) > 1 else metrics.get("avg_efficiency", 0)), unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Active Events</div>
            <div class="metric-value">{:,}</div>
        </div>
        """.format(metrics.get("active_events", 0)), unsafe_allow_html=True)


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


def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<p class="main-header">🚦 TRAFFIX</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #6B7280; font-size: 1.2rem;">The Traffic Insight Agent for DC & Virginia</p>', unsafe_allow_html=True)
    
    # Get POC constraints
    poc_start, poc_end = get_poc_constraints()
    st.info(f"📅 POC Period: {poc_start.strftime('%B %d, %Y')} - {poc_end.strftime('%B %d, %Y')}")
    
    # Sidebar
    with st.sidebar:
        st.markdown("## ⚙️ Configuration")
        
        # Region selection (now with "All")
        region = st.selectbox(
            "Region",
            ["All", "Virginia", "District of Columbia"],
            index=0
        )
        
        # Mode selection
        mode = st.selectbox(
            "Report Mode",
            ["quick", "deep"],
            format_func=lambda x: x.title(),
            index=0
        )
        
        # Detail Level (for "Ask the Analyst")
        st.markdown("### 📝 Detail Level")
        detail_level = st.radio(
            "Choose detail level:",
            ["executive", "manager", "analyst"],
            format_func=lambda x: {
                "executive": "Executive (2-3 sentences)",
                "manager": "Manager (balanced insights)",
                "analyst": "Analyst (deep technical)"
            }[x],
            index=1
        )
        
        # Date Range Selection
        st.markdown("### 📅 Date Range")
        range_type = st.selectbox(
            "Select Range",
            [opt["value"] for opt in DATE_RANGE_OPTIONS],
            format_func=lambda x: next(opt["label"] for opt in DATE_RANGE_OPTIONS if opt["value"] == x),
            index=0  # Default to Last 7 Days
        )
        
        # Custom date picker if Custom selected
        if range_type == "CUSTOM":
            col1, col2 = st.columns(2)
            with col1:
                custom_start = st.date_input(
                    "Start Date",
                    value=poc_start.date(),
                    min_value=poc_start.date(),
                    max_value=poc_end.date()
                )
            with col2:
                custom_end = st.date_input(
                    "End Date",
                    value=poc_end.date(),
                    min_value=poc_start.date(),
                    max_value=poc_end.date()
                )
            date_range = get_date_range_by_type(
                range_type,
                custom_start=datetime.combine(custom_start, datetime.min.time()),
                custom_end=datetime.combine(custom_end, datetime.max.time())
            )
        else:
            date_range = get_date_range_by_type(range_type, reference_date=poc_end)
        
        st.caption(f"📆 {date_range['description']}")
        
        st.markdown("---")
        st.markdown("### 📖 About")
        st.info(
            "TRAFFIX combines structured data (Postgres), "
            "unstructured data (Tavily API), and multi-agent reasoning "
            "to explain WHY traffic patterns change."
        )
    
    # Display metrics dashboard
    try:
        metrics = asyncio.run(get_dashboard_metrics_data(region, date_range))
        display_metrics_dashboard(metrics)
    except Exception as e:
        st.warning(f"Could not load metrics: {str(e)}")
    
    st.markdown("---")
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["🤖 Ask TRAFFIX", "📈 Dashboard", "🗺️ Map View"])
    
    with tab1:
        st.markdown("## Ask TRAFFIX")
        st.markdown("Get AI-powered insights about traffic patterns and congestion.")
        
        # Query input
        query = st.text_area(
            "Your Question",
            placeholder="What happened on I-395 yesterday? Why was traffic bad in Arlington County?",
            height=100,
            help="Ask about specific roads, counties, or general patterns. Even in 'All' region mode, you can ask about specific locations."
        )
        
        # Generate button
        if st.button("Generate Report", type="primary", use_container_width=True):
            if not query:
                st.warning("Please enter a question")
            else:
                with st.spinner("Analyzing traffic data..."):
                    try:
                        result = asyncio.run(run_analysis(
                            query,
                            mode,
                            region,
                            date_range,
                            detail_level
                        ))
                        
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
                        
                        # Display metrics for deep mode
                        if mode == "deep":
                            metrics = result.get("evaluation_metrics")
                            if metrics:
                                st.markdown("---")
                                st.markdown("### 📊 Quality Metrics")
                                overall = metrics.get("overall_score", 0)
                                st.metric("Overall Quality Score", f"{overall:.2%}")
                        
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
        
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
                
                # Get trip data for the date range
                trips = asyncio.run(queries.get_trips_by_region(
                    region,
                    start_date=date_range["start"],
                    end_date=date_range["end"]
                ))
                
                if trips:
                    df_trips = pd.DataFrame(trips)
                    
                    # Charts
                    st.markdown("### Hourly Metrics")
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Group by hour if multiple days
                        if len(df_trips["date"].unique()) > 1:
                            hourly_avg = df_trips.groupby("hour").agg({
                                "total_car_travel_actual": "mean",
                                "total_car_travel_forecast": "mean"
                            }).reset_index()
                            
                            fig1 = go.Figure()
                            fig1.add_trace(go.Scatter(
                                x=hourly_avg["hour"],
                                y=hourly_avg["total_car_travel_actual"],
                                mode="lines+markers",
                                name="Actual (Avg)",
                                line=dict(color="blue", width=2)
                            ))
                            fig1.add_trace(go.Scatter(
                                x=hourly_avg["hour"],
                                y=hourly_avg["total_car_travel_forecast"],
                                mode="lines+markers",
                                name="Forecast (Avg)",
                                line=dict(color="orange", width=2, dash="dash")
                            ))
                            fig1.update_layout(
                                title="Average Hourly Traffic Volume",
                                xaxis_title="Hour of Day",
                                yaxis_title="Total Car Travel",
                                hovermode="x unified",
                                height=400
                            )
                        else:
                            fig1 = go.Figure()
                            fig1.add_trace(go.Scatter(
                                x=df_trips["hour"],
                                y=df_trips["total_car_travel_actual"],
                                mode="lines+markers",
                                name="Actual",
                                line=dict(color="blue", width=2)
                            ))
                            fig1.add_trace(go.Scatter(
                                x=df_trips["hour"],
                                y=df_trips["total_car_travel_forecast"],
                                mode="lines+markers",
                                name="Forecast",
                                line=dict(color="orange", width=2, dash="dash")
                            ))
                            fig1.update_layout(
                                title="Hourly Traffic Volume",
                                xaxis_title="Hour of Day",
                                yaxis_title="Total Car Travel",
                                hovermode="x unified",
                                height=400
                            )
                        st.plotly_chart(fig1, use_container_width=True)
                        
                    with col2:
                        # Reliability & Efficiency
                        if len(df_trips["date"].unique()) > 1:
                            hourly_avg = df_trips.groupby("hour").agg({
                                "network_reliability": "mean",
                                "network_efficiency": "mean"
                            }).reset_index()
                            
                            fig2 = go.Figure()
                            fig2.add_trace(go.Scatter(
                                x=hourly_avg["hour"],
                                y=hourly_avg["network_reliability"],
                                mode="lines+markers",
                                name="Reliability (Avg)",
                                line=dict(color="green", width=2)
                            ))
                            fig2.add_trace(go.Scatter(
                                x=hourly_avg["hour"],
                                y=hourly_avg["network_efficiency"],
                                mode="lines+markers",
                                name="Efficiency (Avg)",
                                line=dict(color="purple", width=2)
                            ))
                            fig2.update_layout(
                                title="Average Network Performance",
                                xaxis_title="Hour of Day",
                                yaxis_title="Percentage",
                                hovermode="x unified",
                                height=400
                            )
                        else:
                            fig2 = go.Figure()
                            fig2.add_trace(go.Scatter(
                                x=df_trips["hour"],
                                y=df_trips["network_reliability"],
                                mode="lines+markers",
                                name="Reliability",
                                line=dict(color="green", width=2)
                            ))
                            fig2.add_trace(go.Scatter(
                                x=df_trips["hour"],
                                y=df_trips["network_efficiency"],
                                mode="lines+markers",
                                name="Efficiency",
                                line=dict(color="purple", width=2)
                            ))
                            fig2.update_layout(
                                title="Network Performance",
                                xaxis_title="Hour of Day",
                                yaxis_title="Percentage",
                                hovermode="x unified",
                                height=400
                            )
                        st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("No trip data available for selected date range")
                    
            except Exception as e:
                st.error(f"Error loading dashboard: {str(e)}")
    
    with tab3:
        st.markdown("## Traffic Events Map")
        
        # Note about region
        if region == "All":
            st.info("📍 Showing events from both DC and Virginia")
        
        # Fetch events
        with st.spinner("Loading map data..."):
            try:
                asyncio.run(initialize_database())
                queries = get_traffic_queries()
                
                events = asyncio.run(queries.get_events_by_region(
                    region=region,
                    start_time=date_range["start"],
                    end_time=date_range["end"],
                    limit=500
                ))
                
                if events:
                    st.info(f"Showing {len(events)} events")
                    
                    # Create map centered appropriately
                    if region == "District of Columbia":
                        center_lat, center_lon = 38.9072, -77.0369
                    elif region == "Virginia":
                        center_lat, center_lon = 37.4316, -78.6569
                    else:  # All
                        center_lat, center_lon = 38.5, -77.5
                    
                    m = folium.Map(
                        location=[center_lat, center_lon],
                        zoom_start=9 if region == "All" else 10,
                        tiles="OpenStreetMap"
                    )
                    
                    # Add event markers
                    for event in events[:200]:  # Limit for performance
                        lat = event.get("latitude")
                        lon = event.get("longitude")
                        
                        if lat and lon:
                            event_type = event.get("event_details_level_1", "other")
                            color_map = {
                                "crash": "red",
                                "roadwork": "orange",
                                "weather": "blue",
                                "congestion": "yellow"
                            }
                            color = color_map.get(event_type.lower(), "gray")
                            
                            popup_text = f"""
                            <b>{event.get('event_details_level_1', 'Unknown')}</b><br>
                            Road: {event.get('road', 'N/A')}<br>
                            County: {event.get('county', 'N/A')}<br>
                            State: {event.get('state', 'N/A')}<br>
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
                    
                    st_folium(m, width=1200, height=600)
                    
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
                        if region == "All":
                            st.markdown("**Events by State:**")
                            state_counts = df_events["state"].value_counts()
                            for state, count in state_counts.items():
                                st.markdown(f"- {state}: {count} events")
                            st.markdown("")
                        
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

