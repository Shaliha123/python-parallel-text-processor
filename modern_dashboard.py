import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Page config
st.set_page_config(
    page_title="Sentiment Analysis Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Minimal orange theme
st.markdown("""
<style>
    .main { padding: 1rem; }
    .stSidebar { background-color: #f8f9fa; }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #FF6B35;
    }
    .upload-card {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        border: 2px dashed #FF6B35;
        text-align: center;
        margin: 1rem 0;
    }
    .nav-item {
        padding: 0.5rem 1rem;
        margin: 0.2rem 0;
        border-radius: 8px;
        cursor: pointer;
    }
    .nav-item:hover { background-color: #fff3e0; }
    .nav-active { background-color: #FF6B35; color: white; }
    h1 { color: #FF6B35; }
</style>
""", unsafe_allow_html=True)

# Sidebar Navigation
with st.sidebar:
    st.markdown("## 📊 Navigation")
    page = st.selectbox("", ["📤 Upload & Process", "📈 View Analytics", "⚙️ Configure Rules", "❓ Help"])

# Header
st.markdown("# Sentiment Analysis Dashboard")
st.markdown("*Professional text processing and sentiment analysis system*")
st.divider()

# Main Content
if "📤 Upload & Process" in page:
    # Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Total Reviews", "0", "0")
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Positive %", "0%", "0%")
        st.markdown('</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Negative %", "0%", "0%")
        st.markdown('</div>', unsafe_allow_html=True)
    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg Score", "0.0", "0.0")
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("### 📁 Upload Files")
    
    # Upload Card
    st.markdown('<div class="upload-card">', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Drag and drop your files here",
        type=['csv', 'txt'],
        help="Supported formats: CSV, TXT | Max size: 200MB"
    )
    st.markdown("**Supported formats:** CSV, TXT | **Max size:** 200MB")
    st.markdown('</div>', unsafe_allow_html=True)
    
    if uploaded_file:
        st.success(f"✅ File uploaded: {uploaded_file.name}")
        if st.button("🚀 Process Reviews", type="primary"):
            with st.spinner("Processing..."):
                st.success("✅ Processing complete!")

elif "📈 View Analytics" in page:
    # Sample data for demo
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("### 📊 Sentiment Distribution")
        fig = px.pie(
            values=[60, 30, 10],
            names=['Positive', 'Negative', 'Neutral'],
            color_discrete_sequence=['#FF6B35', '#FF9F1C', '#FFD23F']
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### 📈 Score Distribution")
        fig = px.histogram(
            x=[-2, -1, 0, 1, 2, 1, 0, -1, 2, 1],
            nbins=10,
            color_discrete_sequence=['#FF6B35']
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Filters
    st.markdown("### 🔍 Filters")
    col1, col2 = st.columns(2)
    with col1:
        sentiment_filter = st.selectbox("Filter by Sentiment", ["All", "Positive", "Negative", "Neutral"])
    with col2:
        score_range = st.slider("Score Range", -5, 5, (-5, 5))

elif "⚙️ Configure Rules" in page:
    st.markdown("### ⚙️ Sentiment Rules Configuration")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Positive Words**")
        positive_words = st.text_area("Enter positive words (comma-separated)", 
                                    "good, great, excellent, amazing, love")
        
    with col2:
        st.markdown("**Negative Words**")
        negative_words = st.text_area("Enter negative words (comma-separated)",
                                    "bad, terrible, awful, hate, worst")
    
    st.markdown("**Scoring Weights**")
    positive_weight = st.slider("Positive Word Weight", 0.1, 2.0, 1.0)
    negative_weight = st.slider("Negative Word Weight", 0.1, 2.0, 1.0)
    
    if st.button("💾 Save Configuration", type="primary"):
        st.success("✅ Configuration saved successfully!")

else:  # Help page
    st.markdown("### ❓ Help & Documentation")
    
    with st.expander("🚀 Getting Started"):
        st.markdown("""
        1. **Upload** your CSV or TXT files
        2. **Configure** sentiment rules if needed
        3. **Process** reviews to get sentiment scores
        4. **View** analytics and insights
        """)
    
    with st.expander("📊 Understanding Metrics"):
        st.markdown("""
        - **Positive %**: Percentage of reviews with positive sentiment
        - **Negative %**: Percentage of reviews with negative sentiment
        - **Average Score**: Mean sentiment score across all reviews
        """)
    
    with st.expander("⚙️ Configuration"):
        st.markdown("""
        - Add custom positive/negative words
        - Adjust scoring weights
        - Configure processing parameters
        """)