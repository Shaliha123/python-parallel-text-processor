"""
Updated Streamlit App using Modular Structure
"""

import streamlit as st
import pandas as pd
import time
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta

# Import our modular system
from modules import SentimentAnalysisSystem, quick_analyze_file, quick_search, quick_export

# Page config
st.set_page_config(
    page_title="Amazon Review Sentiment Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items=None
)

# Custom CSS - Modern Enterprise Design
st.markdown("""
    <style>
    /* Global Styles */
    .main {
        background-color: #f5f6fa;
        padding: 0;
    }
    
    .block-container {
        max-width: 1200px;
        padding: 2rem 3rem;
        margin: 0 auto;
    }
    
    /* Header Styles */
    .main-header {
        font-size: 3.5rem;
        font-weight: 700;
        color: #2c3e50;
        text-align: center;
        padding: 2rem 0;
        margin-bottom: 1rem;
        letter-spacing: -0.02em;
    }
    
    .main-subtitle {
        font-size: 1.2rem;
        color: #7f8c8d;
        font-weight: 400;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    /* Module Cards */
    .module-card {
        background: white;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
        border-left: 4px solid #FF6B35;
        margin: 1rem 0;
        transition: transform 0.2s ease;
    }
    
    .module-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    }
    
    /* Button Styling */
    .stButton > button {
        background: linear-gradient(135deg, #FF6B35, #FF8C42);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.8rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(255, 107, 53, 0.3);
    }
    
    /* Hide Streamlit Elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# Initialize system
@st.cache_resource
def get_sentiment_system():
    return SentimentAnalysisSystem()

system = get_sentiment_system()

# Header
st.markdown("""
<div class="main-header">Amazon Review Sentiment Analyzer</div>
<div class="main-subtitle">Modular enterprise sentiment analysis platform</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### Navigation")
    page = st.radio("", [
        "📤 Text Breaker & Loader", 
        "⚡ Rule Checker & Scorer", 
        "🔍 Search & File Saver", 
        "🔧 Text Storage Improver",
        "📊 System Dashboard"
    ])
    
    st.markdown("---")
    st.markdown("### System Status")
    
    # Get system status
    status = system.get_system_status()
    if status['success']:
        db_stats = status['database_stats']
        st.metric("Total Records", f"{db_stats.get('total_records', 0):,}")
        st.metric("Avg Score", f"{db_stats.get('avg_score', 0):.2f}")
        st.metric("Positive %", f"{db_stats.get('positive_percentage', 0):.1f}%")
    else:
        st.info("No data yet")

# ==================== MODULE 1: TEXT BREAKER & LOADER ====================
if "Text Breaker & Loader" in page:
    st.markdown("## 📤 Text Breaker and Loader Module")
    st.markdown("*Breaks text using multi-tasking groups. Uses patterns for first filters.*")
    
    with st.container():
        st.markdown('<div class="module-card">', unsafe_allow_html=True)
        
        st.markdown("### File Upload & Processing")
        
        # File upload options
        upload_method = st.radio(
            "Choose upload method:",
            ["Upload File", "Load from Path"],
            horizontal=True
        )
        
        file_path = None
        
        if upload_method == "Upload File":
            uploaded_file = st.file_uploader(
                "Choose a CSV file",
                type=['csv'],
                help="Upload your review dataset"
            )
            
            if uploaded_file is not None:
                # Save uploaded file temporarily
                file_path = f"temp_{uploaded_file.name}"
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                st.success(f"File uploaded: {uploaded_file.name}")
        
        else:
            file_path = st.text_input(
                "Enter file path:",
                placeholder="E:\\data\\reviews.csv"
            )
        
        # Processing options
        col1, col2 = st.columns(2)
        with col1:
            sample_size = st.number_input("Sample Size (0 = All)", 0, 1000000, 0)
        with col2:
            use_filters = st.checkbox("Apply Text Filters", value=True)
        
        # Process button
        if st.button("🔄 Process File", type="primary") and file_path:
            with st.spinner("Processing file..."):
                try:
                    # Use the modular system
                    result = system.process_file_complete(
                        file_path, 
                        sample_size if sample_size > 0 else None,
                        use_multiprocessing=True,
                        save_to_db=True
                    )
                    
                    if result['success']:
                        st.success("✅ File processed successfully!")
                        
                        # Show results
                        col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                        
                        with col_r1:
                            st.metric("Records Processed", f"{result['record_count']:,}")
                        with col_r2:
                            st.metric("Processing Time", f"{result['processing_times']['total_processing']:.2f}s")
                        with col_r3:
                            avg_score = result['scoring_stats']['avg_score']
                            st.metric("Average Score", f"{avg_score:.2f}")
                        with col_r4:
                            positive_ratio = result['scoring_stats']['positive_ratio']
                            st.metric("Positive %", f"{positive_ratio*100:.1f}%")
                        
                        # Show quality metrics
                        quality = result['quality_metrics']
                        st.markdown("### Data Quality Assessment")
                        
                        col_q1, col_q2, col_q3 = st.columns(3)
                        with col_q1:
                            st.metric("Quality Score", f"{quality['quality_score']:.1f}/100")
                        with col_q2:
                            st.metric("Non-Empty Texts", f"{quality['non_empty_texts']:,}")
                        with col_q3:
                            st.metric("Avg Text Length", f"{quality['avg_text_length']:.0f} chars")
                        
                        # Show sample results
                        with st.expander("📋 Sample Results"):
                            sample_df = result['results_df'].head(10)[['score', 'category']]
                            st.dataframe(sample_df, use_container_width=True)
                    
                    else:
                        st.error(f"❌ Processing failed: {result['error']}")
                
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
        
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== MODULE 2: RULE CHECKER & SCORER ====================
elif "Rule Checker & Scorer" in page:
    st.markdown("## ⚡ Rule Checker and Scorer Module")
    st.markdown("*Scores in tasks at the same time. Saves results in a simple database for getting back.*")
    
    with st.container():
        st.markdown('<div class="module-card">', unsafe_allow_html=True)
        
        st.markdown("### Sentiment Scoring Configuration")
        
        # Word list management
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Manage Word Lists")
            
            category = st.selectbox("Category", ["positive", "negative", "intensifiers", "negations"])
            action = st.selectbox("Action", ["add", "remove", "optimize"])
            
            if action in ["add", "remove"]:
                words_input = st.text_input("Words (comma-separated)", placeholder="good, excellent, amazing")
                words = [w.strip() for w in words_input.split(",") if w.strip()] if words_input else []
            else:
                words = []
            
            if st.button("Apply Changes"):
                result = system.manage_word_lists(action, category, words)
                if result['success']:
                    st.success(f"✅ {action.title()} completed successfully!")
                    if action == "optimize":
                        st.info(f"Removed {result['total_removed']} poorly performing words")
                else:
                    st.error(f"❌ {result['error']}")
        
        with col2:
            st.markdown("#### Test Scoring")
            
            test_text = st.text_area("Test Review Text", placeholder="Enter a review to test scoring...")
            test_rating = st.selectbox("Rating (optional)", ["None", "1", "2", "3", "4", "5"])
            
            if st.button("🧪 Test Score") and test_text:
                rating_val = None if test_rating == "None" else int(test_rating)
                score, category = system.rule_engine.calculate_sentiment_score(test_text, rating_val)
                
                col_t1, col_t2, col_t3 = st.columns(3)
                with col_t1:
                    st.metric("Score", f"{score:.2f}")
                with col_t2:
                    st.metric("Category", category)
                with col_t3:
                    sentiment = "Positive" if score > 0 else "Negative" if score < 0 else "Neutral"
                    st.metric("Sentiment", sentiment)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Database results
        st.markdown('<div class="module-card">', unsafe_allow_html=True)
        st.markdown("### Recent Processing Results")
        
        # Get recent results
        recent_results = system.search_engine.get_top_results(10, by_score=False)
        
        if not recent_results.empty:
            # Show summary stats
            col_s1, col_s2, col_s3, col_s4 = st.columns(4)
            
            with col_s1:
                st.metric("Recent Records", len(recent_results))
            with col_s2:
                st.metric("Avg Score", f"{recent_results['score'].mean():.2f}")
            with col_s3:
                positive_pct = (recent_results['score'] > 0).sum() / len(recent_results) * 100
                st.metric("Positive %", f"{positive_pct:.1f}%")
            with col_s4:
                unique_batches = recent_results['batch_id'].nunique() if 'batch_id' in recent_results.columns else 0
                st.metric("Processing Batches", unique_batches)
            
            # Show data table
            display_cols = ['score', 'category', 'created_at']
            available_cols = [col for col in display_cols if col in recent_results.columns]
            
            if available_cols:
                st.dataframe(recent_results[available_cols], use_container_width=True)
        else:
            st.info("No results found. Process some files first.")
        
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== MODULE 3: SEARCH & FILE SAVER ====================
elif "Search & File Saver" in page:
    st.markdown("## 🔍 Search Checker and File Saver Module")
    st.markdown("*Lets you search and save to csv files. Sends email summaries of checks.*")
    
    with st.container():
        st.markdown('<div class="module-card">', unsafe_allow_html=True)
        
        st.markdown("### Advanced Search")
        
        # Search filters
        col1, col2 = st.columns(2)
        
        with col1:
            text_search = st.text_input("🔍 Search in text", placeholder="Enter keywords...")
            
            score_range = st.slider("Score Range", -20.0, 20.0, (-20.0, 20.0))
            
            # Get available categories
            try:
                all_results = system.search_engine.advanced_search({})
                available_categories = all_results['category'].unique().tolist() if 'category' in all_results.columns else []
            except:
                available_categories = ["Highly Recommended", "Recommended", "Average", "Below Average", "Not Recommended"]
            
            selected_categories = st.multiselect("Categories", available_categories, default=available_categories)
        
        with col2:
            # Date range
            date_range = st.date_input(
                "Date Range",
                value=(datetime.now() - timedelta(days=30), datetime.now()),
                help="Select date range for search"
            )
            
            limit_results = st.number_input("Limit Results", 0, 10000, 1000)
        
        # Search button
        if st.button("🔍 Search Database", type="primary"):
            search_filters = {
                'text_search': text_search if text_search else None,
                'min_score': score_range[0],
                'max_score': score_range[1],
                'categories': selected_categories,
                'start_date': datetime.combine(date_range[0], datetime.min.time()) if len(date_range) > 0 else None,
                'end_date': datetime.combine(date_range[1], datetime.max.time()) if len(date_range) > 1 else None,
                'limit': limit_results if limit_results > 0 else None
            }
            
            with st.spinner("Searching..."):
                search_result = system.search_and_analyze(search_filters)
                
                if search_result['success']:
                    df = search_result['results_df']
                    analysis = search_result['analysis']
                    
                    if not df.empty:
                        st.success(f"✅ Found {len(df):,} results")
                        
                        # Show analysis
                        if analysis.get('score_statistics'):
                            col_a1, col_a2, col_a3, col_a4 = st.columns(4)
                            
                            stats = analysis['score_statistics']
                            with col_a1:
                                st.metric("Mean Score", f"{stats['mean']:.2f}")
                            with col_a2:
                                st.metric("Median Score", f"{stats['median']:.2f}")
                            with col_a3:
                                st.metric("Min Score", f"{stats['min']:.2f}")
                            with col_a4:
                                st.metric("Max Score", f"{stats['max']:.2f}")
                        
                        # Store results in session state for export
                        st.session_state['search_results'] = df
                        st.session_state['search_filters'] = search_filters
                        
                        # Show sample results
                        display_cols = ['score', 'category', 'created_at']
                        available_cols = [col for col in display_cols if col in df.columns]
                        
                        if available_cols:
                            st.dataframe(df[available_cols].head(20), use_container_width=True)
                    else:
                        st.info("No results found for the specified criteria")
                else:
                    st.error(f"❌ Search failed: {search_result['error']}")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Export and Email section
        if 'search_results' in st.session_state:
            st.markdown('<div class="module-card">', unsafe_allow_html=True)
            st.markdown("### Export & Email Results")
            
            df = st.session_state['search_results']
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 📁 Export to File")
                
                export_format = st.selectbox("Format", ["csv", "xlsx", "json", "summary"])
                export_filename = st.text_input("Filename", value=f"sentiment_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                
                if st.button("💾 Export File"):
                    file_path = f"{export_filename}.{export_format}"
                    result = system.export_results(df, file_path, export_format)
                    
                    if result['success']:
                        st.success(f"✅ Exported {result['record_count']:,} records to {file_path}")
                        
                        # Provide download
                        try:
                            with open(file_path, 'rb') as f:
                                st.download_button(
                                    label="📥 Download File",
                                    data=f.read(),
                                    file_name=file_path,
                                    mime="application/octet-stream"
                                )
                        except:
                            pass
                    else:
                        st.error(f"❌ Export failed: {result['error']}")
            
            with col2:
                st.markdown("#### 📧 Send Email Report")
                
                recipient_email = st.text_input("Recipient Email", placeholder="example@email.com")
                
                if st.button("📧 Send Report"):
                    if recipient_email:
                        result = system.send_email_report(
                            recipient_email, 
                            df, 
                            st.session_state.get('search_filters', {})
                        )
                        
                        if result['success']:
                            st.success(f"✅ Report sent to {recipient_email}")
                        else:
                            st.error(f"❌ Email failed: {result['error']}")
                    else:
                        st.error("Please enter recipient email")
            
            st.markdown('</div>', unsafe_allow_html=True)

# ==================== MODULE 4: TEXT STORAGE IMPROVER ====================
elif "Text Storage Improver" in page:
    st.markdown("## 🔧 Text Storage Improver Module")
    st.markdown("*Builds and keeps good lists. Handles changes with little work.*")
    
    with st.container():
        st.markdown('<div class="module-card">', unsafe_allow_html=True)
        
        st.markdown("### System Optimization")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 🚀 Performance Optimization")
            
            if st.button("🔧 Optimize System", type="primary"):
                with st.spinner("Optimizing system..."):
                    result = system.optimize_system()
                    
                    if result['success']:
                        st.success("✅ System optimization completed!")
                        
                        opt_results = result['optimization_results']
                        
                        # Show optimization results
                        if 'word_optimization' in opt_results:
                            word_opt = opt_results['word_optimization']
                            st.info(f"📝 Removed {word_opt['total_removed']} poorly performing words")
                        
                        if 'database_optimization' in opt_results:
                            db_opt = opt_results['database_optimization']
                            st.info(f"🗄️ Database: Removed {db_opt.get('duplicates_removed', 0)} duplicates, {db_opt.get('old_records_removed', 0)} old records")
                        
                        st.info("💾 Cache cleared successfully")
                    else:
                        st.error(f"❌ Optimization failed: {result['error']}")
            
            st.markdown("#### 📊 System Health")
            
            if st.button("🔍 Check System Health"):
                status = system.get_system_status()
                
                if status['success']:
                    health = status['system_health']
                    
                    # Database health
                    if 'database' in health:
                        db_health = health['database']
                        st.metric("Database Size", f"{db_health.get('database_size_mb', 0):.1f} MB")
                        st.metric("Duplicate Groups", db_health.get('duplicate_groups', 0))
                        st.metric("Indexes", db_health.get('indexes_count', 0))
                    
                    # Cache health
                    if 'cache' in health:
                        cache_health = health['cache']
                        st.metric("Cache Hit Rate", f"{cache_health.get('hit_rate', 0):.1f}%")
                        st.metric("Memory Items", cache_health.get('memory_items', 0))
                else:
                    st.error("❌ Could not retrieve system health")
        
        with col2:
            st.markdown("#### 📈 Performance Metrics")
            
            # Get performance summary
            status = system.get_system_status()
            if status['success'] and 'performance_metrics' in status:
                perf_metrics = status['performance_metrics']
                
                if perf_metrics:
                    for metric_name, stats in perf_metrics.items():
                        if 'avg' in stats:
                            st.metric(
                                metric_name.replace('_', ' ').title(),
                                f"{stats['avg']:.3f}s",
                                f"±{stats['std']:.3f}s"
                            )
                else:
                    st.info("No performance metrics available yet")
            
            st.markdown("#### 🔄 Database Backup")
            
            if st.button("💾 Create Backup"):
                try:
                    backup_path = system.db_optimizer.create_backup()
                    st.success(f"✅ Backup created: {backup_path}")
                    
                    # Provide download
                    try:
                        with open(backup_path, 'rb') as f:
                            st.download_button(
                                label="📥 Download Backup",
                                data=f.read(),
                                file_name=backup_path,
                                mime="application/octet-stream"
                            )
                    except:
                        pass
                except Exception as e:
                    st.error(f"❌ Backup failed: {str(e)}")
        
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== MODULE 5: SYSTEM DASHBOARD ====================
else:  # System Dashboard
    st.markdown("## 📊 System Dashboard")
    st.markdown("*Comprehensive overview of all modules and system performance*")
    
    # Get comprehensive system status
    status = system.get_system_status()
    
    if status['success']:
        db_stats = status['database_stats']
        
        # Overview metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Records", f"{db_stats.get('total_records', 0):,}")
        with col2:
            st.metric("Total Batches", f"{db_stats.get('total_batches', 0):,}")
        with col3:
            st.metric("Average Score", f"{db_stats.get('avg_score', 0):.2f}")
        with col4:
            st.metric("Positive %", f"{db_stats.get('positive_percentage', 0):.1f}%")
        with col5:
            st.metric("Negative %", f"{db_stats.get('negative_percentage', 0):.1f}%")
        
        # Charts
        if db_stats.get('total_records', 0) > 0:
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                st.markdown("### Category Distribution")
                
                category_dist = db_stats.get('category_distribution', {})
                if category_dist:
                    fig1 = px.pie(
                        values=list(category_dist.values()),
                        names=list(category_dist.keys()),
                        color_discrete_sequence=px.colors.qualitative.Set3
                    )
                    st.plotly_chart(fig1, use_container_width=True)
            
            with col_chart2:
                st.markdown("### System Health Overview")
                
                # Create a simple health score visualization
                health_metrics = {
                    'Database': 85,  # Could be calculated based on actual metrics
                    'Cache': status['cache_stats'].get('hit_rate', 0),
                    'Performance': 90,  # Could be calculated based on performance metrics
                    'Storage': 75   # Could be calculated based on storage optimization
                }
                
                fig2 = go.Figure(data=go.Scatterpolar(
                    r=list(health_metrics.values()),
                    theta=list(health_metrics.keys()),
                    fill='toself',
                    name='System Health'
                ))
                
                fig2.update_layout(
                    polar=dict(
                        radialaxis=dict(
                            visible=True,
                            range=[0, 100]
                        )),
                    showlegend=False,
                    height=400
                )
                
                st.plotly_chart(fig2, use_container_width=True)
        
        # Module status
        st.markdown("### Module Status")
        
        modules_status = [
            {"Module": "Text Breaker & Loader", "Status": "✅ Active", "Last Used": "Recently"},
            {"Module": "Rule Checker & Scorer", "Status": "✅ Active", "Last Used": "Recently"},
            {"Module": "Search & File Saver", "Status": "✅ Active", "Last Used": "Recently"},
            {"Module": "Text Storage Improver", "Status": "✅ Active", "Last Used": "Recently"}
        ]
        
        modules_df = pd.DataFrame(modules_status)
        st.dataframe(modules_df, use_container_width=True, hide_index=True)
        
        # Recent activity
        st.markdown("### Recent Activity")
        
        try:
            recent_activity = system.search_engine.get_top_results(5, by_score=False)
            if not recent_activity.empty:
                activity_cols = ['score', 'category', 'created_at']
                available_cols = [col for col in activity_cols if col in recent_activity.columns]
                
                if available_cols:
                    st.dataframe(recent_activity[available_cols], use_container_width=True)
            else:
                st.info("No recent activity")
        except:
            st.info("No recent activity")
    
    else:
        st.error(f"❌ Could not load system status: {status['error']}")

# Footer
st.markdown("---")
st.markdown("*Modular Sentiment Analysis System - Enterprise Grade Performance*")