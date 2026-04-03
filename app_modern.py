import streamlit as st
import pandas as pd
import sqlite3
import time
import plotly.express as px
import plotly.graph_objects as go
from scoring_engine import calculate_product_score
from email_utils import send_report_email, validate_email
import os
from multiprocessing import Pool, cpu_count
import numpy as np

# Page config
st.set_page_config(
    page_title="Amazon Review Sentiment Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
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
    
    /* Main Container Card */
    .main-container {
        background: white;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        padding: 3rem;
        margin: 2rem 0;
    }
    
    /* Header Styles */
    .main-header {
        text-align: center;
        margin-bottom: 3rem;
    }
    
    .main-title {
        font-size: 3.5rem;
        font-weight: 700;
        color: #2c3e50;
        margin-bottom: 0.5rem;
        letter-spacing: -0.02em;
    }
    
    .main-subtitle {
        font-size: 1.2rem;
        color: #7f8c8d;
        font-weight: 400;
        margin-bottom: 0;
    }
    
    /* Step Section */
    .step-section {
        margin: 3rem 0;
    }
    
    .step-title {
        font-size: 1.8rem;
        font-weight: 600;
        color: #2c3e50;
        margin-bottom: 1rem;
        position: relative;
    }
    
    .step-number {
        color: #FF6B35;
        border-bottom: 3px solid #FF6B35;
        padding-bottom: 2px;
    }
    
    .step-divider {
        height: 1px;
        background: linear-gradient(to right, #ecf0f1, transparent);
        margin: 1.5rem 0;
    }
    
    /* Upload Method Selection */
    .upload-method-container {
        margin: 2rem 0;
    }
    
    .stRadio > div {
        flex-direction: row;
        gap: 2rem;
    }
    
    .stRadio > div > label {
        background: white;
        border: 2px solid #ecf0f1;
        border-radius: 8px;
        padding: 1rem 1.5rem;
        cursor: pointer;
        transition: all 0.3s ease;
        font-weight: 500;
        color: #2c3e50;
    }
    
    .stRadio > div > label:hover {
        border-color: #FF6B35;
        background: #fff5f0;
    }
    
    .stRadio > div > label[data-checked="true"] {
        border-color: #FF6B35;
        background: #FF6B35;
        color: white;
    }
    
    /* Upload Area */
    .upload-area {
        border: 2px dashed #bdc3c7;
        border-radius: 12px;
        padding: 3rem;
        text-align: center;
        background: #fafbfc;
        transition: all 0.3s ease;
        margin: 2rem 0;
        position: relative;
    }
    
    .upload-area:hover {
        border-color: #FF6B35;
        background: #fff5f0;
    }
    
    .upload-icon {
        font-size: 3rem;
        color: #bdc3c7;
        margin-bottom: 1rem;
    }
    
    .upload-text {
        font-size: 1.3rem;
        font-weight: 600;
        color: #2c3e50;
        margin-bottom: 0.5rem;
    }
    
    .upload-subtext {
        font-size: 1rem;
        color: #7f8c8d;
        margin-bottom: 2rem;
    }
    
    .browse-button {
        background: transparent;
        border: 2px solid #FF6B35;
        color: #FF6B35;
        padding: 0.8rem 2rem;
        border-radius: 8px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
        font-size: 1rem;
    }
    
    .browse-button:hover {
        background: #FF6B35;
        color: white;
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(255, 107, 53, 0.3);
    }
    
    /* File Upload Styling */
    .stFileUploader {
        border: none;
        background: transparent;
    }
    
    .stFileUploader > div {
        border: none;
        background: transparent;
    }
    
    .stFileUploader label {
        display: none;
    }
    
    /* Success States */
    .upload-success {
        background: #d5f4e6;
        border: 2px solid #27ae60;
        border-radius: 8px;
        padding: 1.5rem;
        margin: 1rem 0;
        color: #27ae60;
        font-weight: 600;
    }
    
    /* Metrics Cards */
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
        border-left: 4px solid #FF6B35;
        transition: transform 0.2s ease;
    }
    
    .metric-card:hover {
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
    
    /* Responsive Design */
    @media (max-width: 768px) {
        .block-container {
            padding: 1rem;
        }
        
        .main-container {
            padding: 2rem;
        }
        
        .main-title {
            font-size: 2.5rem;
        }
        
        .stRadio > div {
            flex-direction: column;
        }
    }
    </style>
""", unsafe_allow_html=True)

DB_NAME = "amazon_reviews.db"

# Header
st.markdown("""
<div class="main-container">
    <div class="main-header">
        <h1 class="main-title">Amazon Review Sentiment Analyzer</h1>
        <p class="main-subtitle">Enterprise sentiment analysis platform for customer review insights</p>
    </div>
""", unsafe_allow_html=True)

# Simple navigation without sidebar
page_options = ["Upload & Process", "View Analytics", "Configure Rules", "Help"]
page = st.selectbox("Navigate to:", page_options, label_visibility="collapsed")

# ==================== PAGE 1: UPLOAD & PROCESS ====================
if page == "Upload & Process":
    
    # Step 1 Section
    st.markdown("""
    <div class="step-section">
        <h2 class="step-title"><span class="step-number">Step 1:</span> Upload Your Data</h2>
        <div class="step-divider"></div>
    </div>
    """, unsafe_allow_html=True)
    
    # Upload method selection with modern styling
    st.markdown('<div class="upload-method-container">', unsafe_allow_html=True)
    upload_method = st.radio(
        "",
        ["Upload File (<20GB)", "Load from Disk (Large Files)"],
        horizontal=True,
        label_visibility="collapsed"
    )
    st.markdown('</div>', unsafe_allow_html=True)
    
    df = None
    
    if upload_method == "Upload File (<20GB)":
        # Modern upload area
        st.markdown("""
        <div class="upload-area">
            <div class="upload-icon">☁️</div>
            <div class="upload-text">Drag and drop file here</div>
            <div class="upload-subtext">Limit 200MB per file • CSV, TXT</div>
        </div>
        """, unsafe_allow_html=True)
        
        # File uploader (hidden behind custom UI)
        uploaded_file = st.file_uploader(
            "Choose file",
            type=["csv", "txt"],
            label_visibility="collapsed",
            key="file_upload"
        )
        
        # Browse button
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            if st.button("Browse Files", key="browse_btn", use_container_width=True):
                st.info("Please use the file uploader above to select your file.")
        
        if uploaded_file is not None:
            # Success state
            st.markdown(f"""
            <div class="upload-success">
                ✅ File uploaded successfully: {uploaded_file.name} ({uploaded_file.size / (1024*1024):.2f} MB)
            </div>
            """, unsafe_allow_html=True)
            
            with st.spinner('Loading file...'):
                df = pd.read_csv(uploaded_file, low_memory=False)
    
    else:
        # Disk loading option
        st.markdown("""
        <div class="upload-area">
            <div class="upload-icon">💾</div>
            <div class="upload-text">Load from Disk</div>
            <div class="upload-subtext">Enter the full path to your large CSV file</div>
        </div>
        """, unsafe_allow_html=True)
        
        file_path = st.text_input(
            "File Path",
            placeholder="E:\\data\\reviews.csv",
            help="Enter the complete path to your CSV file",
            label_visibility="collapsed"
        )
        
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            load_button = st.button("Load File", type="primary", use_container_width=True)
        
        if file_path and load_button:
            try:
                import os
                if not os.path.exists(file_path):
                    st.error("❌ File not found! Please check the path.")
                else:
                    file_size = os.path.getsize(file_path) / (1024*1024*1024)  # GB
                    st.markdown(f"""
                    <div class="upload-success">
                        ✅ File found: {file_size:.2f} GB
                    </div>
                    """, unsafe_allow_html=True)
                    
                    with st.spinner('Loading large file...'):
                        progress_bar = st.progress(0)
                        for i in range(100):
                            time.sleep(0.01)
                            progress_bar.progress(i + 1)
                        
                        df = pd.read_csv(file_path, low_memory=False)
                    
                    st.markdown(f"""
                    <div class="upload-success">
                        ✅ File loaded successfully - {len(df):,} records
                    </div>
                    """, unsafe_allow_html=True)
            except Exception as e:
                st.error(f"❌ Error loading file: {str(e)}")
    
    if df is not None:
        st.markdown(f"""
        <div class="upload-success">
            🎉 File processed successfully - {len(df):,} records found
        </div>
        """, unsafe_allow_html=True)
        
        # Step 2 Section
        st.markdown("""
        <div class="step-section">
            <h2 class="step-title"><span class="step-number">Step 2:</span> Configure Columns</h2>
            <div class="step-divider"></div>
        </div>
        """, unsafe_allow_html=True)
        
        # Auto-detect columns (simplified)
        def auto_detect_review_column(df):
            possible_names = ['reviewText', 'review_text', 'text', 'verified_reviews', 
                            'reviews.text', 'body', 'content', 'summary', 'review', 
                            'reviewContent', 'review_content', 'comment', 'comments']
            
            for col in df.columns:
                if col in possible_names:
                    return col
            
            for col in df.columns:
                col_lower = col.lower()
                if any(name.lower() in col_lower for name in ['review', 'text', 'content', 'comment']):
                    sample = str(df[col].iloc[0])
                    if len(sample) > 30 and ' ' in sample:
                        return col
            
            return df.columns[0]
        
        def auto_detect_rating_column(df):
            possible_names = ['rating', 'ratings', 'star', 'stars', 'score']
            
            for col in df.columns:
                if col.lower() in possible_names:
                    return col
            
            return 'None'
        
        detected_review_col = auto_detect_review_column(df)
        detected_rating_col = auto_detect_rating_column(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Review Text Column")
            review_column = st.selectbox(
                "Which column contains the review text?",
                options=df.columns.tolist(),
                index=df.columns.tolist().index(detected_review_col),
                help="Select the column with customer reviews/comments"
            )
        
        with col2:
            st.markdown("### Rating Column (Optional)")
            rating_options = ['None'] + df.columns.tolist()
            default_rating_idx = rating_options.index(detected_rating_col) if detected_rating_col in rating_options else 0
            
            rating_column = st.selectbox(
                "Which column contains ratings?",
                options=rating_options,
                index=default_rating_idx,
                help="Select the column with star ratings (1-5)"
            )
        
        # Step 3 Section
        st.markdown("""
        <div class="step-section">
            <h2 class="step-title"><span class="step-number">Step 3:</span> Run Analysis</h2>
            <div class="step-divider"></div>
        </div>
        """, unsafe_allow_html=True)
        
        # Processing options
        col_opt1, col_opt2, col_opt3 = st.columns(3)
        with col_opt1:
            sample_size = st.number_input("Sample Size (0 = All)", 0, len(df), 0, help="Process subset for testing")
        with col_opt2:
            use_multiprocessing = st.checkbox("Use Multiprocessing", value=True, help="Enable parallel processing")
        with col_opt3:
            save_results = st.checkbox("Save to Database", value=True, help="Store results in SQLite database")
        
        # Analysis button
        col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
        
        with col_btn2:
            analyze_button = st.button(
                "Analyze Reviews & Store Results", 
                type="primary", 
                use_container_width=True
            )
            
        if analyze_button:
            if len(str(df[review_column].iloc[0])) == 0:
                st.error("❌ The selected review column is empty. Please select a different column.")
            else:
                with st.spinner('Processing reviews...'):
                    start_time = time.time()
                    
                    # Prepare data
                    process_df = df.sample(n=sample_size) if sample_size > 0 else df
                    reviews = process_df[review_column].values
                    ratings = process_df[rating_column].values if rating_column != 'None' else [None] * len(process_df)
                    
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    total_rows = len(process_df)
                    
                    scores = []
                    categories = []
                    
                    # Simple processing
                    for i in range(total_rows):
                        review = reviews[i]
                        rating = ratings[i]
                        
                        # Calculate sentiment
                        result = calculate_product_score(review, rating)
                        scores.append(result['sentiment_score'])
                        categories.append(result['sentiment_category'])
                        
                        # Update progress
                        if i % 100 == 0 or i == total_rows - 1:
                            progress = (i + 1) / total_rows
                            progress_bar.progress(progress)
                            status_text.info(f"Processed: {i + 1:,}/{total_rows:,} reviews ({progress*100:.1f}%)")
                    
                    end_time = time.time()
                    processing_time = end_time - start_time
                    
                    # Save to database if enabled
                    if save_results:
                        results_df = process_df.copy()
                        results_df['sentiment_score'] = scores
                        results_df['sentiment_category'] = categories
                        results_df['processing_time'] = processing_time
                        results_df['processed_at'] = pd.Timestamp.now()
                        
                        conn = sqlite3.connect(DB_NAME)
                        results_df.to_sql('reviews', conn, if_exists='append', index=False)
                        conn.close()
                    
                    # Success message
                    st.success("✅ Analysis Complete!")
                    
                    # Results summary
                    col_res1, col_res2, col_res3, col_res4 = st.columns(4)
                    
                    positive_count = sum(1 for cat in categories if cat == 'Positive')
                    negative_count = sum(1 for cat in categories if cat == 'Negative')
                    neutral_count = sum(1 for cat in categories if cat == 'Neutral')
                    avg_score = np.mean(scores)
                    
                    with col_res1:
                        st.metric("Processing Time", f"{processing_time:.2f}s")
                    with col_res2:
                        st.metric("Positive Reviews", f"{positive_count:,}", f"{(positive_count/total_rows)*100:.1f}%")
                    with col_res3:
                        st.metric("Negative Reviews", f"{negative_count:,}", f"{(negative_count/total_rows)*100:.1f}%")
                    with col_res4:
                        st.metric("Neutral Reviews", f"{neutral_count:,}", f"{(neutral_count/total_rows)*100:.1f}%")
                    
                    st.info("Navigate to 'View Analytics' to see detailed insights")

# ==================== OTHER PAGES ====================
elif page == "View Analytics":
    st.markdown("## Analytics Dashboard")
    st.info("Upload and process data first to view analytics.")

elif page == "Configure Rules":
    st.markdown("## Configure Sentiment Rules")
    st.info("Customize sentiment analysis rules here.")

else:  # Help
    st.markdown("## Help & Documentation")
    st.info("Step-by-step guide and documentation.")

# Close the main container
st.markdown('</div>', unsafe_allow_html=True)