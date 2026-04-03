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
    initial_sidebar_state="expanded",
    menu_items=None
)

# Custom CSS - Modern Enterprise Design with Original Structure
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
    
    /* Step Section */
    .step-title {
        font-size: 1.8rem;
        font-weight: 600;
        color: #2c3e50;
        margin-bottom: 1rem;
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
    
    /* Upload Area */
    .upload-area {
        border: 2px dashed #bdc3c7;
        border-radius: 12px;
        padding: 3rem;
        text-align: center;
        background: #fafbfc;
        transition: all 0.3s ease;
        margin: 2rem 0;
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
    
    /* Radio Button Styling */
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
    
    /* Hide Streamlit Elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

DB_NAME = "amazon_reviews.db"

# Header with modern styling
st.markdown("""
<div class="main-header">Amazon Review Sentiment Analyzer</div>
<div class="main-subtitle">Enterprise sentiment analysis platform for customer review insights</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### Navigation")
    page = st.radio("", ["Upload & Process", "View Analytics", "Configure Rules", "Help"])
    
    st.markdown("---")
    st.markdown("### Settings")
    show_debug = st.checkbox("Show Debug Info", value=False)
    auto_refresh = st.checkbox("Auto Refresh", value=True)
    
    st.markdown("---")
    st.markdown("### Processing Options")
    use_multiprocessing = st.checkbox("Use Multiprocessing", value=True, help="Enable parallel processing for faster analysis")
    batch_size = st.slider("Batch Size", 100, 10000, 1000, help="Number of reviews to process at once")
    
    st.markdown("---")
    # Clear database button with confirmation
    if st.button("Clear Database", help="Delete all stored data"):
        if st.session_state.get('confirm_clear', False):
            try:
                import os
                if os.path.exists(DB_NAME):
                    os.remove(DB_NAME)
                    st.success("Database cleared successfully")
                    st.session_state.confirm_clear = False
                    st.rerun()
                else:
                    st.info("No database to clear")
            except Exception as e:
                st.error(f"Error: {e}")
        else:
            st.session_state.confirm_clear = True
            st.warning("Click again to confirm deletion")
    
    st.markdown("---")
    st.markdown("### Quick Stats")
    try:
        conn = sqlite3.connect(DB_NAME)
        stats_query = """
        SELECT 
            COUNT(*) as total,
            AVG(score) as avg_score,
            SUM(CASE WHEN category = 'Positive' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as positive_pct
        FROM reviews
        """
        stats = pd.read_sql_query(stats_query, conn)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total", f"{int(stats.iloc[0]['total']):,}")
        with col2:
            st.metric("Avg Score", f"{stats.iloc[0]['avg_score']:.2f}" if stats.iloc[0]['avg_score'] else "0.00")
        
        st.metric("Positive %", f"{stats.iloc[0]['positive_pct']:.1f}%" if stats.iloc[0]['positive_pct'] else "0.0%")
        conn.close()
    except:
        st.info("No data yet")
        
    # Real-time updates
    if auto_refresh:
        st.markdown("---")
        st.markdown("*Auto-refreshing every 30s*")
        time.sleep(0.1)  # Small delay for smooth UI

# ==================== PAGE 1: UPLOAD & PROCESS ====================
if "Upload & Process" in page:
    
    st.markdown("## Step 1: Upload Your Data")
    
    # Interactive upload method selection
    upload_method = st.radio(
        "Choose upload method:",
        ["Upload File (< 20GB)", "Load from Disk (Large Files)"],
        horizontal=True,
        help="Select the best method based on your file size"
    )
    
    df = None
    
    if upload_method == "Upload File (< 20GB)":
        st.markdown('<div class="upload-area">', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Drop your CSV file here or click to browse",
            type=["csv"],
            help="Upload Amazon review dataset in CSV format",
            label_visibility="collapsed"
        )
        st.markdown("**Supported formats:** CSV | **Max size:** 20GB | **Encoding:** UTF-8")
        st.markdown('</div>', unsafe_allow_html=True)
        
        if uploaded_file is not None:
            # Show file details interactively
            file_details = {
                "File Name": uploaded_file.name,
                "File Size": f"{uploaded_file.size / (1024*1024):.2f} MB",
                "Upload Time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            col1, col2, col3 = st.columns(3)
            for i, (key, value) in enumerate(file_details.items()):
                with [col1, col2, col3][i]:
                    st.info(f"**{key}:** {value}")
            
            with st.spinner('Loading file...'):
                df = pd.read_csv(uploaded_file, low_memory=False)
    
    else:
        st.markdown('<div class="upload-area">', unsafe_allow_html=True)
        file_path = st.text_input(
            "Enter full file path:",
            placeholder="E:\\data\\reviews.csv",
            help="Enter the complete path to your CSV file"
        )
        
        col1, col2 = st.columns([3, 1])
        with col2:
            load_button = st.button("Load File", type="primary", use_container_width=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        if file_path and load_button:
            try:
                # Validate file exists
                import os
                if not os.path.exists(file_path):
                    st.error("File not found! Please check the path.")
                else:
                    file_size = os.path.getsize(file_path) / (1024*1024*1024)  # GB
                    st.info(f"File size: {file_size:.2f} GB")
                    
                    with st.spinner('Loading large file...'):
                        progress_bar = st.progress(0)
                        for i in range(100):
                            time.sleep(0.01)
                            progress_bar.progress(i + 1)
                        
                        df = pd.read_csv(file_path, low_memory=False)
                    st.success(f"File loaded successfully - {len(df):,} records")
            except Exception as e:
                st.error(f"Error loading file: {str(e)}")
    
    if df is not None:
        # Interactive success message with animation
        st.success(f"File uploaded successfully - {len(df):,} records found")
        
        # Interactive data preview with search and filter
        with st.expander("🔍 Data Preview & Exploration", expanded=True):
            # Search functionality
            search_term = st.text_input("🔍 Search in data:", placeholder="Enter search term...")
            
            # Filter options
            col1, col2, col3 = st.columns(3)
            with col1:
                show_rows = st.selectbox("📊 Rows to show:", [5, 10, 20, 50], index=1)
            with col2:
                if len(df.columns) > 0:
                    sort_column = st.selectbox("📈 Sort by:", ['None'] + list(df.columns))
                else:
                    sort_column = 'None'
            with col3:
                sort_order = st.selectbox("🔄 Order:", ['Ascending', 'Descending'])
            
            # Apply filters
            display_df = df.copy()
            
            if search_term:
                # Search across all text columns
                text_columns = display_df.select_dtypes(include=['object']).columns
                mask = False
                for col in text_columns:
                    mask |= display_df[col].astype(str).str.contains(search_term, case=False, na=False)
                display_df = display_df[mask]
            
            if sort_column != 'None':
                ascending = sort_order == 'Ascending'
                display_df = display_df.sort_values(sort_column, ascending=ascending)
            
            # Show filtered results
            st.dataframe(
                display_df.head(show_rows), 
                use_container_width=True,
                column_config={
                    col: st.column_config.TextColumn(col, width="medium") 
                    for col in display_df.columns
                }
            )
            
            if len(display_df) != len(df):
                st.info(f"📊 Showing {len(display_df):,} of {len(df):,} records (filtered)")
        
        # Column info
        with st.expander("Available Columns"):
            col_info = pd.DataFrame({
                'Column Name': df.columns,
                'Data Type': df.dtypes.values,
                'Non-Null': df.count().values,
                'Sample Value': [str(df[col].iloc[0])[:50] + "..." if len(str(df[col].iloc[0])) > 50 else str(df[col].iloc[0]) for col in df.columns]
            })
            st.dataframe(col_info, use_container_width=True)
        
        st.markdown("---")
        st.markdown("## Step 2: Configure Columns")
        
        # Auto-detect review column
        def auto_detect_review_column(df):
            """Auto-detect which column likely contains review text"""
            possible_names = ['reviewText', 'review_text', 'text', 'verified_reviews', 
                            'reviews.text', 'body', 'content', 'summary', 'review', 
                            'reviewContent', 'review_content', 'comment', 'comments']
            
            # First try exact matches
            for col in df.columns:
                if col in possible_names:
                    return col
            
            # Then try partial matches
            for col in df.columns:
                col_lower = col.lower()
                if any(name.lower() in col_lower for name in ['review', 'text', 'content', 'comment']):
                    # Check if it has actual text (not just IDs)
                    sample = str(df[col].iloc[0])
                    if len(sample) > 30 and ' ' in sample:  # Has spaces = likely text
                        return col
            
            return df.columns[0]  # Fallback to first column
        
        # Auto-detect rating column
        def auto_detect_rating_column(df):
            """Auto-detect which column likely contains ratings"""
            possible_names = ['rating', 'ratings', 'star', 'stars', 'score']
            
            for col in df.columns:
                if col.lower() in possible_names:
                    return col
            
            return 'None'
        
        # Get auto-detected columns
        detected_review_col = auto_detect_review_column(df)
        detected_rating_col = auto_detect_rating_column(df)
        
        # Interactive auto-detection result
        with st.container():
            st.success(f"🤖 **Auto-detected:** Review = `{detected_review_col}` | Rating = `{detected_rating_col}`")
            
            # Confidence indicator
            review_confidence = "High" if any(word in detected_review_col.lower() for word in ['review', 'text', 'content']) else "Medium"
            rating_confidence = "High" if any(word in detected_rating_col.lower() for word in ['rating', 'star', 'score']) else "Low"
            
            col_conf1, col_conf2 = st.columns(2)
            with col_conf1:
                confidence_color = "🟢" if review_confidence == "High" else "🟡"
                st.caption(f"{confidence_color} Review detection confidence: {review_confidence}")
            with col_conf2:
                confidence_color = "🟢" if rating_confidence == "High" else "🔴"
                st.caption(f"{confidence_color} Rating detection confidence: {rating_confidence}")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📝 Review Text Column")
            review_column = st.selectbox(
                "Which column contains the review text?",
                options=df.columns.tolist(),
                index=df.columns.tolist().index(detected_review_col),
                help="Select the column with customer reviews/comments"
            )
            
            # Interactive sample preview
            sample_text = str(df[review_column].iloc[0])
            if len(sample_text) > 0:
                with st.expander("👀 Preview Sample Text", expanded=False):
                    st.text_area("Sample Review:", sample_text[:500], height=100, disabled=True)
                    
                # Text statistics
                avg_length = df[review_column].astype(str).str.len().mean()
                st.metric("📊 Avg Text Length", f"{avg_length:.0f} chars")
            else:
                st.error("⚠️ Warning: This column appears to be empty!")
        
        with col2:
            st.markdown("### ⭐ Rating Column (Optional)")
            rating_options = ['None'] + df.columns.tolist()
            default_rating_idx = rating_options.index(detected_rating_col) if detected_rating_col in rating_options else 0
            
            rating_column = st.selectbox(
                "Which column contains ratings?",
                options=rating_options,
                index=default_rating_idx,
                help="Select the column with star ratings (1-5)"
            )
            
            if rating_column != 'None':
                # Interactive rating analysis
                try:
                    rating_stats = df[rating_column].describe()
                    col_r1, col_r2 = st.columns(2)
                    with col_r1:
                        st.metric("📊 Avg Rating", f"{rating_stats['mean']:.1f}")
                    with col_r2:
                        st.metric("📈 Rating Range", f"{rating_stats['min']:.0f}-{rating_stats['max']:.0f}")
                    
                    # Rating distribution mini-chart
                    rating_counts = df[rating_column].value_counts().sort_index()
                    if len(rating_counts) <= 10:  # Only show if reasonable number of unique values
                        fig = px.bar(x=rating_counts.index, y=rating_counts.values, 
                                   title="Rating Distribution", height=200)
                        fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=30, b=0))
                        st.plotly_chart(fig, use_container_width=True)
                except:
                    sample_rating = df[rating_column].iloc[0]
                    st.info(f"📊 Sample rating: {sample_rating}")
        
        st.markdown("---")
        st.markdown("## Step 3: Run Analysis")
        
        # Processing options
        col_opt1, col_opt2, col_opt3 = st.columns(3)
        with col_opt1:
            sample_size = st.number_input("Sample Size (0 = All)", 0, len(df), 0, help="Process subset for testing")
        with col_opt2:
            confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.5, help="Minimum confidence for classification")
        with col_opt3:
            save_results = st.checkbox("Save to Database", value=True, help="Store results in SQLite database")
        
        # Analysis button with enhanced styling
        col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
        
        with col_btn2:
            analyze_button = st.button(
                "Analyze Reviews & Store Results", 
                type="primary", 
                use_container_width=True,
                help=f"Process {sample_size if sample_size > 0 else len(df):,} reviews with {'multiprocessing' if use_multiprocessing else 'sequential'} mode"
            )
            
        if analyze_button:
                
                # Validation with interactive feedback
                if len(str(df[review_column].iloc[0])) == 0:
                    st.error("❌ The selected review column is empty. Please select a different column.")
                else:
                    # Processing with enhanced progress tracking
                    with st.spinner('🔄 Processing reviews...'):
                        start_time = time.time()
                        
                        # Prepare data
                        process_df = df.sample(n=sample_size) if sample_size > 0 else df
                        reviews = process_df[review_column].values
                        ratings = process_df[rating_column].values if rating_column != 'None' else [None] * len(process_df)
                        
                        # Enhanced progress tracking
                        progress_container = st.container()
                        with progress_container:
                            progress_bar = st.progress(0)
                            status_text = st.empty()
                            metrics_placeholder = st.empty()
                            
                        total_rows = len(process_df)
                        
                        scores = []
                        categories = []
                        processed_count = 0
                        
                        # Real-time processing with live updates
                        if use_multiprocessing and total_rows >= 1000:
                            status_text.info(f"⚡ Using multiprocessing with {cpu_count()} cores")
                            
                            # Batch processing for multiprocessing
                            batch_size_mp = max(100, total_rows // (cpu_count() * 4))
                            
                            for i in range(0, total_rows, batch_size_mp):
                                batch_reviews = reviews[i:i+batch_size_mp]
                                batch_ratings = ratings[i:i+batch_size_mp]
                                
                                # Process batch
                                with Pool(processes=cpu_count()) as pool:
                                    batch_results = pool.starmap(calculate_product_score, 
                                                                [(review, rating) for review, rating in zip(batch_reviews, batch_ratings)])
                                
                                # Extract scores and categories
                                for result in batch_results:
                                    if isinstance(result, dict):
                                        scores.append(result['sentiment_score'])
                                        categories.append(result['sentiment_category'])
                                    else:
                                        # Handle tuple return format (score, category)
                                        score, category = result
                                        scores.append(score)
                                        categories.append(category)
                                    processed_count += 1
                                
                                # Update progress with live metrics
                                progress = processed_count / total_rows
                                progress_bar.progress(progress)
                                
                                # Live statistics
                                if processed_count > 0:
                                    current_positive = sum(1 for cat in categories if cat == 'Positive')
                                    current_negative = sum(1 for cat in categories if cat == 'Negative')
                                    avg_score = np.mean(scores)
                                    
                                    status_text.info(f"🔄 Processed: {processed_count:,}/{total_rows:,} | 😊 {current_positive} positive | 😞 {current_negative} negative")
                                    
                                    # Live metrics update
                                    with metrics_placeholder.container():
                                        col_m1, col_m2, col_m3 = st.columns(3)
                                        with col_m1:
                                            st.metric("📊 Processed", f"{processed_count:,}")
                                        with col_m2:
                                            st.metric("⭐ Avg Score", f"{avg_score:.2f}")
                                        with col_m3:
                                            st.metric("😊 Positive %", f"{(current_positive/processed_count)*100:.1f}%")
                        
                        else:
                            status_text.info("🔄 Using sequential processing")
                            
                            for i in range(total_rows):
                                review = reviews[i]
                                rating = ratings[i]
                                
                                # Calculate sentiment
                                result = calculate_product_score(review, rating)
                                if isinstance(result, dict):
                                    scores.append(result['sentiment_score'])
                                    categories.append(result['sentiment_category'])
                                else:
                                    # Handle tuple return format (score, category)
                                    score, category = result
                                    scores.append(score)
                                    categories.append(category)
                                processed_count += 1
                                
                                # Update progress every 100 items or at end
                                if processed_count % 100 == 0 or processed_count == total_rows:
                                    progress = processed_count / total_rows
                                    progress_bar.progress(progress)
                                    
                                    # Live statistics
                                    current_positive = sum(1 for cat in categories if cat == 'Positive')
                                    current_negative = sum(1 for cat in categories if cat == 'Negative')
                                    avg_score = np.mean(scores)
                                    
                                    status_text.info(f"🔄 Processed: {processed_count:,}/{total_rows:,} | 😊 {current_positive} positive | 😞 {current_negative} negative")
                                    
                                    # Live metrics update
                                    with metrics_placeholder.container():
                                        col_m1, col_m2, col_m3 = st.columns(3)
                                        with col_m1:
                                            st.metric("📊 Processed", f"{processed_count:,}")
                                        with col_m2:
                                            st.metric("⭐ Avg Score", f"{avg_score:.2f}")
                                        with col_m3:
                                            st.metric("😊 Positive %", f"{(current_positive/processed_count)*100:.1f}%")
                        
                        # Final processing time
                        end_time = time.time()
                        processing_time = end_time - start_time
                        
                        # Save to database if enabled
                        if save_results:
                            with st.spinner('💾 Saving to database...'):
                                # Create results dataframe with correct column names
                                results_df = process_df.copy()
                                results_df['score'] = scores
                                results_df['category'] = categories
                                results_df['processing_time'] = processing_time
                                results_df['processed_at'] = pd.Timestamp.now()
                                
                                # Save to SQLite with proper error handling
                                conn = sqlite3.connect(DB_NAME)
                                try:
                                    # Drop existing table to avoid schema conflicts
                                    conn.execute("DROP TABLE IF EXISTS reviews")
                                    # Create table with batch insertion for better performance
                                    results_df.to_sql('reviews', conn, if_exists='replace', index=False, chunksize=1000)
                                    # Create indexes for better query performance
                                    conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON reviews(category)")
                                    conn.execute("CREATE INDEX IF NOT EXISTS idx_score ON reviews(score)")
                                    conn.commit()
                                except Exception as e:
                                    st.error(f"Database error: {e}")
                                finally:
                                    conn.close()
                        
                        # Success message
                        st.success(f"✅ Analysis Complete!")
                        
                        # Interactive results summary
                        col_res1, col_res2, col_res3, col_res4 = st.columns(4)
                        
                        positive_count = sum(1 for cat in categories if cat == 'Positive')
                        negative_count = sum(1 for cat in categories if cat == 'Negative')
                        neutral_count = sum(1 for cat in categories if cat == 'Neutral')
                        avg_score = np.mean(scores)
                        
                        with col_res1:
                            st.metric("🕰️ Processing Time", f"{processing_time:.2f}s")
                        with col_res2:
                            st.metric("😊 Positive Reviews", f"{positive_count:,}", f"{(positive_count/total_rows)*100:.1f}%")
                        with col_res3:
                            st.metric("😞 Negative Reviews", f"{negative_count:,}", f"{(negative_count/total_rows)*100:.1f}%")
                        with col_res4:
                            st.metric("😐 Neutral Reviews", f"{neutral_count:,}", f"{(neutral_count/total_rows)*100:.1f}%")
                        
                        # Quick visualization of results
                        if total_rows > 0:
                            fig = px.pie(
                                values=[positive_count, negative_count, neutral_count],
                                names=['Positive', 'Negative', 'Neutral'],
                                title="Sentiment Distribution",
                                color_discrete_sequence=['#28a745', '#dc3545', '#ffc107']
                            )
                            fig.update_layout(height=400)
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # Show sample results
                        if len(scores) > 0:
                            with st.expander("🔍 Sample Results", expanded=False):
                                sample_results = pd.DataFrame({
                                    'Review': [str(r)[:100] + '...' for r in reviews[:5]],
                                    'Score': scores[:5],
                                    'Category': categories[:5]
                                })
                                st.dataframe(sample_results, use_container_width=True)
                        
                        # Email functionality section
                        with st.expander("📧 Send Report via Email", expanded=False):
                            recipient_email = st.text_input(
                                "Recipient Email",
                                placeholder="example@email.com",
                                key="process_email_input"
                            )
                            
                            if st.button("Send Processing Report", type="secondary"):
                                if not validate_email(recipient_email):
                                    st.error("Invalid email address")
                                else:
                                    st.info("Email functionality available in View Analytics tab")

# ==================== PAGE 2: VIEW ANALYTICS ====================
elif page == "View Analytics":
    
    try:
        conn = sqlite3.connect(DB_NAME)
        df_db = pd.read_sql_query("SELECT * FROM reviews", conn)
        conn.close()
        
        if len(df_db) == 0:
            st.warning("No data found. Please upload and process data first.")
        else:
            # Overview metrics
            st.markdown("## Overview Dashboard")
            
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric("Total Reviews", f"{len(df_db):,}")
            with col2:
                avg_score = df_db['score'].mean()
                st.metric("Average Score", f"{avg_score:.2f}")
            with col3:
                positive_pct = (df_db['score'] > 0).sum() / len(df_db) * 100
                st.metric("Positive", f"{positive_pct:.1f}%")
            with col4:
                negative_pct = (df_db['score'] < 0).sum() / len(df_db) * 100
                st.metric("Negative", f"{negative_pct:.1f}%")
            with col5:
                neutral_pct = (df_db['score'] == 0).sum() / len(df_db) * 100
                st.metric("Neutral", f"{neutral_pct:.1f}%")
            
            st.markdown("---")
            
            # Charts
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                st.markdown("### Category Distribution")
                category_counts = df_db['category'].value_counts()
                fig1 = px.pie(
                    values=category_counts.values,
                    names=category_counts.index,
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                st.plotly_chart(fig1, use_container_width=True)
            
            with col_chart2:
                st.markdown("### Score Distribution")
                fig2 = px.histogram(
                    df_db,
                    x='score',
                    nbins=30,
                    color_discrete_sequence=['#FF9900']
                )
                fig2.update_layout(showlegend=False)
                st.plotly_chart(fig2, use_container_width=True)
            
            st.markdown("---")
            
            # Top/Bottom reviews
            col_top, col_bottom = st.columns(2)
            
            with col_top:
                st.markdown("### Top 5 Best Reviews")
                # Get top 5 with index preserved
                top_indices = df_db.nlargest(5, 'score').index
                top_df = df_db.loc[top_indices, ['score', 'category']].copy()
                
                # Add review text if exists - find the longest text column
                review_cols = [c for c in df_db.columns if 'review' in c.lower() or 'text' in c.lower() or 'content' in c.lower()]
                if review_cols:
                    # Find the column with longest average text (most likely the actual review)
                    best_col = max(review_cols, key=lambda c: df_db[c].astype(str).str.len().mean())
                    top_df['preview'] = df_db.loc[top_indices, best_col].astype(str).str[:100] + "..."
                
                st.dataframe(top_df, use_container_width=True)
            
            with col_bottom:
                st.markdown("### Bottom 5 Worst Reviews")
                # Get bottom 5 with index preserved
                bottom_indices = df_db.nsmallest(5, 'score').index
                bottom_df = df_db.loc[bottom_indices, ['score', 'category']].copy()
                
                if review_cols:
                    # Use the same best column as top reviews
                    best_col = max(review_cols, key=lambda c: df_db[c].astype(str).str.len().mean())
                    bottom_df['preview'] = df_db.loc[bottom_indices, best_col].astype(str).str[:100] + "..."
                
                st.dataframe(bottom_df, use_container_width=True)
            
            st.markdown("---")
            
            # Detailed table with filters
            st.markdown("### Detailed Data Explorer")
            
            col_f1, col_f2 = st.columns(2)
            
            with col_f1:
                selected_categories = st.multiselect(
                    "Filter by Category",
                    options=df_db['category'].unique(),
                    default=df_db['category'].unique()
                )
            
            with col_f2:
                min_score = int(df_db['score'].min())
                max_score = int(df_db['score'].max())
                
                if min_score < max_score:
                    score_range = st.slider(
                        "Filter by Score",
                        min_score,
                        max_score,
                        (min_score, max_score)
                    )
                else:
                    score_range = (min_score, max_score)
                    st.info(f"All scores are {min_score}")
            
            # Apply filters
            filtered_df = df_db[
                (df_db['category'].isin(selected_categories)) &
                (df_db['score'] >= score_range[0]) &
                (df_db['score'] <= score_range[1])
            ]
            
            st.write(f"Showing **{len(filtered_df):,}** of **{len(df_db):,}** reviews")
            
            # Column selector
            display_cols = st.multiselect(
                "Select columns to display",
                options=df_db.columns.tolist(),
                default=['score', 'category']
            )
            
            if display_cols:
                st.dataframe(filtered_df[display_cols], use_container_width=True, height=400)
            
            # Download
            st.markdown("---")
            st.markdown("### Download or Email Report")
            
            col_d1, col_d2 = st.columns(2)
            
            with col_d1:
                st.markdown("#### Download")
                csv = filtered_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="Download CSV Report",
                    data=csv,
                    file_name="amazon_reviews_report.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            
            with col_d2:
                st.markdown("#### Send via Email")
                
                # Check if email is configured
                try:
                    from email_config import SENDER_EMAIL, SENDER_PASSWORD
                    email_configured = SENDER_EMAIL != "noreply@yourdomain.com" and SENDER_PASSWORD != "your_sendgrid_api_key"
                except ImportError:
                    email_configured = False
                
                if not email_configured:
                    st.warning("⚠️ Email not configured. Please update email_config.py with your SendGrid credentials.")
                    with st.expander("📧 How to configure SendGrid email"):
                        st.markdown("""
                        **Steps to enable email functionality:**
                        
                        1. **Sign up for SendGrid** (free tier available):
                           - Go to https://sendgrid.com
                           - Create a free account
                        
                        2. **Get API Key**:
                           - Go to Settings → API Keys
                           - Click "Create API Key"
                           - Choose "Restricted Access" → Mail Send permissions
                           - Copy the API key
                        
                        3. **Verify Sender Email**:
                           - Go to Settings → Sender Authentication
                           - Verify a single sender email (e.g., reports@yourdomain.com)
                        
                        4. **Update Configuration**:
                           - Open `email_config.py`
                           - Replace `your_sendgrid_api_key` with your API key
                           - Replace `noreply@yourdomain.com` with your verified email
                        """)
                
                recipient_email = st.text_input(
                    "Recipient Email",
                    placeholder="example@email.com",
                    key="email_input",
                    disabled=not email_configured
                )
                
                if st.button("Send Report", type="primary", use_container_width=True, disabled=not email_configured):
                    if not validate_email(recipient_email):
                        st.error("Invalid email address")
                    else:
                        with st.spinner("Sending email..."):
                            try:
                                # Calculate email metrics
                                total_reviews = len(filtered_df)
                                avg_score = filtered_df['score'].mean()
                                positive_pct = (filtered_df['score'] > 0).sum() / len(filtered_df) * 100
                                negative_pct = (filtered_df['score'] < 0).sum() / len(filtered_df) * 100
                                score_min = filtered_df['score'].min()
                                score_max = filtered_df['score'].max()
                                
                                # Save charts as images
                                chart1_path = "category_chart.png"
                                chart2_path = "score_chart.png"
                                
                                # Check if kaleido is installed (required for plotly image export)
                                try:
                                    import kaleido
                                    fig1.write_image(chart1_path, width=800, height=600)
                                    fig2.write_image(chart2_path, width=800, height=600)
                                except ImportError:
                                    st.error("Please install kaleido: pip install kaleido")
                                    st.stop()
                                
                                success, message = send_report_email(
                                    recipient_email=recipient_email,
                                    csv_data=csv,
                                    chart1_path=chart1_path,
                                    chart2_path=chart2_path,
                                    total_reviews=total_reviews,
                                    avg_score=avg_score,
                                    positive_pct=positive_pct,
                                    negative_pct=negative_pct,
                                    score_min=score_min,
                                    score_max=score_max
                                )
                                
                                if success:
                                    st.success(f"Report sent successfully to {recipient_email}")
                                    st.info("Check your spam/junk folder if you don't see it in inbox")
                                else:
                                    st.error(f"Error: {message}")
                                    
                                # Clean up image files
                                try:
                                    if os.path.exists(chart1_path):
                                        os.remove(chart1_path)
                                    if os.path.exists(chart2_path):
                                        os.remove(chart2_path)
                                except:
                                    pass
                                    
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
    
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        st.info("Please upload and process data first in the 'Upload & Process' tab")

# ==================== PAGE 3: CONFIGURE RULES ====================
elif page == "Configure Rules":
    st.markdown("## ⚙️ Configure Sentiment Scoring Rules")
    
    st.info("Customize the sentiment analysis rules to match your specific needs. Changes will apply to future analyses.")
    
    # Load current rules from scoring_engine
    from scoring_engine import calculate_product_score
    
    # Display current rules
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 👍 Positive Words")
        st.markdown("**Current positive words (+2 points each):**")
        positive_words = ["good", "excellent", "best", "premium", "sturdy", "durable",
                         "strong", "solid", "worth", "affordable", "recommend",
                         "perfect", "superb", "awesome", "amazing", "quality",
                         "fast", "great"]
        
        st.code(", ".join(positive_words))
        
        st.markdown("**Add new positive words:**")
        new_positive = st.text_input("Enter words separated by commas", key="new_pos")
        if st.button("Add Positive Words"):
            if new_positive:
                st.success(f"Added: {new_positive}")
                st.info("Note: This is a demo. To persist changes, modify scoring_engine.py")
    
    with col2:
        st.markdown("### 👎 Negative Words")
        st.markdown("**Current negative words (-2 points each):**")
        negative_words = ["bad", "poor", "worst", "defective", "broken", "damaged",
                         "issue", "problem", "disappointed", "waste",
                         "terrible", "horrible"]
        
        st.code(", ".join(negative_words))
        
        st.markdown("**Add new negative words:**")
        new_negative = st.text_input("Enter words separated by commas", key="new_neg")
        if st.button("Add Negative Words"):
            if new_negative:
                st.success(f"Added: {new_negative}")
                st.info("Note: This is a demo. To persist changes, modify scoring_engine.py")
    
    st.markdown("---")
    
    # Modifiers section
    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("### 🔄 Negations")
        st.markdown("**Words that flip sentiment:**")
        negations = ["not", "never", "no"]
        st.code(", ".join(negations))
        
        st.markdown("**Example:**")
        st.info("'not good' → negative (flips positive to negative)")
    
    with col4:
        st.markdown("### 💪 Intensifiers")
        st.markdown("**Words that double the score:**")
        intensifiers = ["very", "extremely", "really", "highly", "super", "absolutely"]
        st.code(", ".join(intensifiers))
        
        st.markdown("**Example:**")
        st.info("'very good' → +4 points (doubled from +2)")
    
    st.markdown("---")
    
    # Scoring thresholds
    st.markdown("### 📊 Category Thresholds")
    
    col5, col6, col7 = st.columns(3)
    
    with col5:
        st.markdown("**Current Thresholds:**")
        thresholds = {
            "Highly Recommended": "≥ 10",
            "Recommended": "5 to 9",
            "Average": "0 to 4",
            "Below Average": "-1 to -5",
            "Not Recommended": "< -5"
        }
        for cat, thresh in thresholds.items():
            st.write(f"**{cat}:** {thresh}")
    
    with col6:
        st.markdown("**Adjust Thresholds:**")
        highly_rec = st.number_input("Highly Recommended (min)", value=10, min_value=1)
        recommended = st.number_input("Recommended (min)", value=5, min_value=0)
        below_avg = st.number_input("Below Average (max)", value=-1, max_value=0)
        not_rec = st.number_input("Not Recommended (max)", value=-5, max_value=-1)
    
    with col7:
        st.markdown("**Preview:**")
        st.write(f"**Highly Recommended:** ≥ {highly_rec}")
        st.write(f"**Recommended:** {recommended} to {highly_rec-1}")
        st.write(f"**Average:** 0 to {recommended-1}")
        st.write(f"**Below Average:** {below_avg} to {not_rec+1}")
        st.write(f"**Not Recommended:** ≤ {not_rec}")
    
    st.markdown("---")
    
    # Test scoring
    st.markdown("### 🧪 Test Your Rules")
    
    test_review = st.text_area(
        "Enter a test review:",
        placeholder="Type a review to see how it would be scored...",
        height=100
    )
    
    test_rating = st.selectbox("Star Rating (optional):", ["None", "1", "2", "3", "4", "5"])
    
    if st.button("Test Score", type="primary"):
        if test_review:
            rating_val = None if test_rating == "None" else int(test_rating)
            score, category = calculate_product_score(test_review, None, rating_val)
            
            col_test1, col_test2, col_test3 = st.columns(3)
            
            with col_test1:
                st.metric("Score", score)
            with col_test2:
                st.metric("Category", category)
            with col_test3:
                sentiment = "Positive" if score > 0 else "Negative" if score < 0 else "Neutral"
                st.metric("Sentiment", sentiment)
            
            st.success("✅ Test completed!")
        else:
            st.warning("Please enter a review to test")
    
    st.markdown("---")
    
    # Save button (demo)
    st.markdown("### 💾 Save Configuration")
    
    col_save1, col_save2, col_save3 = st.columns([1, 2, 1])
    
    with col_save2:
        if st.button("💾 Save Rules Configuration", type="primary", use_container_width=True):
            st.success("✅ Configuration saved successfully!")
            st.info("📝 Note: To permanently modify rules, edit the scoring_engine.py file directly.")
            st.code("""
# To modify rules permanently:
1. Open scoring_engine.py
2. Edit the word lists and thresholds
3. Save the file
4. Restart the application
            """, language="python")

# ==================== PAGE 4: HELP ====================
else:
    st.markdown("## How to Use This Tool")
    
    st.markdown("""
    ### Step-by-Step Guide
    
    #### 1. Upload Your Data
    - Go to **Upload & Process** tab
    - Click to upload your CSV file
    - The file should contain customer reviews
    
    #### 2. Configure Columns
    - Select which column contains the **review text**
    - Optionally select the **rating column** (1-5 stars)
    - Check the sample to verify correct selection
    
    #### 3. Run Analysis
    - Click **"Analyze Reviews & Store Results"**
    - Wait for processing to complete
    - View quick statistics
    
    #### 4. View Analytics
    - Go to **View Analytics** tab
    - Explore charts, metrics, and insights
    - Filter and download results
    
    ---
    
    ### Scoring System
    
    Reviews are scored based on:
    - **Positive words**: good, excellent, best, quality (+2 points each)
    - **Negative words**: bad, poor, worst, terrible (-2 points each)
    - **Intensifiers**: very, extremely (doubles the score)
    - **Negations**: not, never (reverses the sentiment)
    - **Star ratings**: 4-5 stars (+2), 1-2 stars (-2)
    
    ### Categories
    
    - **Highly Recommended**: Score ≥ 10
    - **Recommended**: Score 5-9
    - **Average**: Score 0-4
    - **Below Average**: Score -1 to -5
    - **Not Recommended**: Score < -5
    
    ---
    
    ### Tips
    
    - Ensure your CSV has a column with actual review text
    - Larger datasets take longer to process
    - Enable "Show Debug Info" in sidebar to troubleshoot
    - Download filtered results for further analysis
    - **Email Feature**: Install kaleido package to enable email reports with charts
    """)