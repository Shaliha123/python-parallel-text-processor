# Modular Sentiment Analysis System

## 📁 Directory Structure

```
frontend/
├── modules/                          # Core modular system
│   ├── __init__.py                   # Main module interface
│   ├── text_breaker_loader.py        # Module 1: Text processing & loading
│   ├── rule_checker_scorer.py        # Module 2: Sentiment scoring & database
│   ├── search_file_saver.py          # Module 3: Search & export functionality
│   └── text_storage_improver.py      # Module 4: Performance optimization
├── app_modular.py                    # New modular Streamlit app
├── app.py                           # Original monolithic app (legacy)
├── scoring_engine.py                # Legacy scoring engine
├── email_utils.py                   # Email functionality
├── email_config.py                  # Email configuration
└── README_MODULES.md                # This file
```

## 🏗️ Module Architecture

### Module 1: Text Breaker and Loader
**Purpose**: Breaks text using multi-tasking groups. Uses patterns for first filters.

**Components**:
- `TextBreaker`: Pattern-based text filtering and cleaning
- `DataLoader`: Multi-format file loading with auto-detection
- `MultiTaskProcessor`: Parallel text processing with multiprocessing

**Key Features**:
- Auto-detect file encoding and format
- Pattern-based filtering (emails, URLs, phone numbers)
- Multi-threaded text processing
- Data quality validation
- Column auto-detection

### Module 2: Rule Checker and Scorer
**Purpose**: Scores in tasks at the same time. Saves results in a simple database for getting back.

**Components**:
- `SentimentRuleEngine`: Core sentiment scoring with configurable rules
- `ParallelScorer`: Multi-threaded sentiment analysis
- `DatabaseManager`: SQLite database operations with optimization

**Key Features**:
- Parallel sentiment scoring
- Configurable word lists and thresholds
- Batch processing with progress tracking
- Database storage with indexing
- Performance statistics

### Module 3: Search Checker and File Saver
**Purpose**: Lets you search and save to csv files. Sends email summaries of checks.

**Components**:
- `SearchEngine`: Advanced database search with multiple filters
- `FileExporter`: Multi-format export (CSV, Excel, JSON, Summary)
- `EmailSummaryService`: Professional email reports with attachments

**Key Features**:
- Advanced search with multiple criteria
- Export to multiple formats
- Email reports with HTML templates
- Search result analytics
- Batch export capabilities

### Module 4: Text Storage Improver
**Purpose**: Builds and keeps good lists. Handles changes with little work.

**Components**:
- `WordListManager`: Dynamic word list optimization
- `CacheManager`: Memory and disk caching system
- `DatabaseOptimizer`: Database performance optimization
- `PerformanceMonitor`: System performance tracking

**Key Features**:
- Automatic word list optimization
- Performance-based word removal
- Multi-level caching system
- Database cleanup and optimization
- Performance metrics tracking

## 🚀 Usage Examples

### Quick File Analysis
```python
from modules import quick_analyze_file

# Analyze a file with default settings
result = quick_analyze_file("reviews.csv", sample_size=1000)

if result['success']:
    print(f"Processed {result['record_count']} records")
    print(f"Average score: {result['scoring_stats']['avg_score']:.2f}")
```

### Advanced System Usage
```python
from modules import SentimentAnalysisSystem

# Initialize the system
system = SentimentAnalysisSystem()

# Process a file with custom settings
result = system.process_file_complete(
    "large_dataset.csv",
    sample_size=None,  # Process all records
    use_multiprocessing=True,
    save_to_db=True
)

# Search and analyze results
search_result = system.search_and_analyze({
    'text_search': 'excellent product',
    'min_score': 5.0,
    'categories': ['Highly Recommended', 'Recommended']
})

# Export results
system.export_results(
    search_result['results_df'], 
    "filtered_results.xlsx", 
    "xlsx"
)

# Send email report
system.send_email_report(
    "manager@company.com",
    search_result['results_df']
)
```

### Module-Specific Usage

#### Text Processing
```python
from modules.text_breaker_loader import DataLoader, MultiTaskProcessor

loader = DataLoader()
processor = MultiTaskProcessor()

# Load and process file
df = loader.auto_load_file("reviews.csv")
detected_cols = loader.auto_detect_columns(df)

# Process texts in parallel
texts = df[detected_cols['review_column']].tolist()
processed_texts = processor.process_texts_parallel(texts)
```

#### Sentiment Scoring
```python
from modules.rule_checker_scorer import ParallelScorer, DatabaseManager

scorer = ParallelScorer()
db_manager = DatabaseManager()

# Score texts
results = scorer.score_texts_parallel(texts, ratings)

# Save to database
df_results = pd.DataFrame({
    'text': texts,
    'score': [r[0] for r in results],
    'category': [r[1] for r in results]
})

batch_id = db_manager.save_results(df_results)
```

#### Search and Export
```python
from modules.search_file_saver import SearchEngine, FileExporter

search_engine = SearchEngine()
exporter = FileExporter()

# Advanced search
results = search_engine.advanced_search({
    'text_search': 'quality',
    'min_score': 3.0,
    'categories': ['Recommended']
})

# Export results
exporter.export_to_excel(results, "quality_reviews.xlsx")
```

#### System Optimization
```python
from modules.text_storage_improver import optimize_storage_system, get_system_health

# Optimize entire system
optimization_results = optimize_storage_system()
print(f"Removed {optimization_results['word_optimization']['total_removed']} words")

# Check system health
health = get_system_health()
print(f"Database size: {health['database']['database_size_mb']:.1f} MB")
print(f"Cache hit rate: {health['cache']['hit_rate']:.1f}%")
```

## 🔧 Configuration

### Email Configuration
Update `email_config.py` with your SendGrid credentials:
```python
SMTP_SERVER = "smtp.sendgrid.net"
SMTP_PORT = 587
SENDER_EMAIL = "your-verified-email@yourdomain.com"
SENDER_PASSWORD = "your_sendgrid_api_key"
```

### Database Configuration
The system uses SQLite by default. To use a different database path:
```python
system = SentimentAnalysisSystem(db_path="custom_path.db")
```

### Performance Tuning
Adjust multiprocessing settings:
```python
processor = MultiTaskProcessor(max_workers=8)  # Use 8 CPU cores
scorer = ParallelScorer(max_workers=4)         # Use 4 CPU cores
```

## 📊 Running the Modular App

### Start the new modular application:
```bash
streamlit run app_modular.py
```

### Features of the modular app:
- **Module 1 Tab**: File upload and text processing
- **Module 2 Tab**: Sentiment scoring and word list management
- **Module 3 Tab**: Advanced search and export functionality
- **Module 4 Tab**: System optimization and performance monitoring
- **Dashboard Tab**: Comprehensive system overview

## 🔄 Migration from Legacy App

The original `app.py` is preserved for backward compatibility. To migrate:

1. **Use the new modular app**: `streamlit run app_modular.py`
2. **Update imports**: Replace direct function calls with module imports
3. **Database compatibility**: The new system uses the same database schema
4. **Configuration**: Move settings to the new modular configuration system

## 🎯 Benefits of Modular Architecture

1. **Separation of Concerns**: Each module handles specific functionality
2. **Scalability**: Easy to scale individual components
3. **Maintainability**: Easier to update and debug specific features
4. **Reusability**: Modules can be used independently
5. **Performance**: Optimized for parallel processing and caching
6. **Extensibility**: Easy to add new modules or extend existing ones

## 🔍 Troubleshooting

### Common Issues:

1. **Import Errors**: Ensure you're in the frontend directory when running
2. **Database Errors**: Check if the database file has proper permissions
3. **Email Issues**: Verify SendGrid configuration in `email_config.py`
4. **Performance Issues**: Adjust multiprocessing workers based on your CPU cores

### Debug Mode:
Enable debug logging by setting environment variable:
```bash
export DEBUG=1
streamlit run app_modular.py
```

## 📈 Performance Monitoring

The system includes built-in performance monitoring:
- Processing time tracking
- Cache hit rate monitoring
- Database performance metrics
- Memory usage tracking
- System health indicators

Access these through the System Dashboard or programmatically:
```python
system = SentimentAnalysisSystem()
status = system.get_system_status()
print(status['performance_metrics'])
```