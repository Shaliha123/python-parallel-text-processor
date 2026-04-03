"""
Text Breaker and Loader Module
Breaks text using multi-tasking groups.
Uses patterns for first filters.
"""

import pandas as pd
import numpy as np
import re
from multiprocessing import Pool, cpu_count
from typing import List, Tuple, Optional, Dict, Any
import os
import time

class TextBreaker:
    """Handles text breaking and preprocessing with pattern filtering"""
    
    def __init__(self):
        self.patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'url': r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'special_chars': r'[^\w\s]',
            'extra_spaces': r'\s+',
            'numbers': r'\b\d+\b'
        }
    
    def apply_first_filters(self, text: str) -> str:
        """Apply pattern-based first filters to clean text"""
        if not isinstance(text, str):
            return str(text) if text is not None else ""
        
        # Remove emails and URLs for privacy
        text = re.sub(self.patterns['email'], '[EMAIL]', text)
        text = re.sub(self.patterns['url'], '[URL]', text)
        text = re.sub(self.patterns['phone'], '[PHONE]', text)
        
        # Clean special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?-]', ' ', text)
        
        # Normalize spaces
        text = re.sub(self.patterns['extra_spaces'], ' ', text)
        
        return text.strip().lower()
    
    def break_text_chunks(self, texts: List[str], chunk_size: int = 1000) -> List[List[str]]:
        """Break texts into chunks for multi-tasking processing"""
        chunks = []
        for i in range(0, len(texts), chunk_size):
            chunk = texts[i:i + chunk_size]
            chunks.append(chunk)
        return chunks
    
    def process_text_chunk(self, text_chunk: List[str]) -> List[str]:
        """Process a chunk of texts with filters"""
        return [self.apply_first_filters(text) for text in text_chunk]

class DataLoader:
    """Handles file loading and data preparation"""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.json', '.txt']
        self.text_breaker = TextBreaker()
    
    def detect_file_encoding(self, file_path: str) -> str:
        """Detect file encoding"""
        try:
            import chardet
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)
                result = chardet.detect(raw_data)
                return result['encoding'] or 'utf-8'
        except:
            return 'utf-8'
    
    def load_csv_file(self, file_path: str, **kwargs) -> pd.DataFrame:
        """Load CSV file with encoding detection"""
        encoding = self.detect_file_encoding(file_path)
        try:
            return pd.read_csv(file_path, encoding=encoding, **kwargs)
        except UnicodeDecodeError:
            return pd.read_csv(file_path, encoding='latin-1', **kwargs)
    
    def load_excel_file(self, file_path: str, **kwargs) -> pd.DataFrame:
        """Load Excel file"""
        return pd.read_excel(file_path, **kwargs)
    
    def load_json_file(self, file_path: str) -> pd.DataFrame:
        """Load JSON file"""
        return pd.read_json(file_path)
    
    def load_text_file(self, file_path: str) -> pd.DataFrame:
        """Load text file as single column DataFrame"""
        encoding = self.detect_file_encoding(file_path)
        with open(file_path, 'r', encoding=encoding) as f:
            lines = f.readlines()
        return pd.DataFrame({'text': [line.strip() for line in lines if line.strip()]})
    
    def auto_load_file(self, file_path: str, **kwargs) -> pd.DataFrame:
        """Auto-detect and load file based on extension"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.csv':
            return self.load_csv_file(file_path, **kwargs)
        elif file_ext in ['.xlsx', '.xls']:
            return self.load_excel_file(file_path, **kwargs)
        elif file_ext == '.json':
            return self.load_json_file(file_path)
        elif file_ext == '.txt':
            return self.load_text_file(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
    
    def auto_detect_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """Auto-detect review and rating columns"""
        review_candidates = ['reviewText', 'review_text', 'text', 'verified_reviews', 
                           'reviews.text', 'body', 'content', 'summary', 'review', 
                           'reviewContent', 'review_content', 'comment', 'comments']
        
        rating_candidates = ['rating', 'ratings', 'star', 'stars', 'score']
        
        detected = {'review_column': None, 'rating_column': None}
        
        # Detect review column
        for col in df.columns:
            if col in review_candidates:
                detected['review_column'] = col
                break
        
        if not detected['review_column']:
            # Try partial matches
            for col in df.columns:
                col_lower = col.lower()
                if any(candidate.lower() in col_lower for candidate in ['review', 'text', 'content', 'comment']):
                    # Check if it has actual text
                    try:
                        sample = str(df[col].iloc[0])
                        if len(sample) > 30 and ' ' in sample:
                            detected['review_column'] = col
                            break
                    except:
                        continue
        
        # Fallback to first column
        if not detected['review_column']:
            detected['review_column'] = df.columns[0]
        
        # Detect rating column
        for col in df.columns:
            if col.lower() in rating_candidates:
                # Verify it contains numeric-like data
                try:
                    sample_values = df[col].dropna().head(10)
                    # Check if values can be converted to numbers
                    numeric_count = 0
                    for val in sample_values:
                        try:
                            float(val)
                            numeric_count += 1
                        except:
                            pass
                    
                    # If most values are numeric, it's likely a rating column
                    if numeric_count >= len(sample_values) * 0.7:
                        detected['rating_column'] = col
                        break
                except:
                    continue
        
        return detected

class MultiTaskProcessor:
    """Handles multi-tasking text processing"""
    
    def __init__(self, max_workers: Optional[int] = None):
        self.max_workers = max_workers or max(1, cpu_count() - 1)
        self.text_breaker = TextBreaker()
    
    def process_texts_parallel(self, texts: List[str], chunk_size: int = 1000) -> List[str]:
        """Process texts in parallel using multiprocessing"""
        if len(texts) < 1000:  # Use sequential for small datasets
            return [self.text_breaker.apply_first_filters(text) for text in texts]
        
        # Break into chunks
        chunks = self.text_breaker.break_text_chunks(texts, chunk_size)
        
        # Process chunks in parallel
        with Pool(processes=self.max_workers) as pool:
            processed_chunks = pool.map(self.text_breaker.process_text_chunk, chunks)
        
        # Flatten results
        processed_texts = []
        for chunk in processed_chunks:
            processed_texts.extend(chunk)
        
        return processed_texts
    
    def get_processing_stats(self, texts: List[str]) -> Dict[str, Any]:
        """Get statistics about text processing"""
        if not texts:
            return {}
        
        text_lengths = [len(str(text)) for text in texts]
        
        return {
            'total_texts': len(texts),
            'avg_length': np.mean(text_lengths),
            'min_length': min(text_lengths),
            'max_length': max(text_lengths),
            'empty_texts': sum(1 for text in texts if not str(text).strip()),
            'recommended_chunk_size': max(100, len(texts) // (self.max_workers * 4))
        }

# Main interface functions
def load_and_process_file(file_path: str, sample_size: Optional[int] = None, 
                         apply_filters: bool = True) -> Tuple[pd.DataFrame, Dict[str, str], Dict[str, Any]]:
    """
    Main function to load and process a file
    
    Returns:
        - DataFrame with loaded data
        - Dictionary with detected columns
        - Dictionary with processing statistics
    """
    loader = DataLoader()
    processor = MultiTaskProcessor()
    
    # Load file
    df = loader.auto_load_file(file_path)
    
    # Sample if requested
    if sample_size and sample_size < len(df):
        df = df.sample(n=sample_size).reset_index(drop=True)
    
    # Auto-detect columns
    detected_columns = loader.auto_detect_columns(df)
    
    # Apply filters if requested
    if apply_filters and detected_columns['review_column']:
        review_col = detected_columns['review_column']
        texts = df[review_col].astype(str).tolist()
        
        # Get processing stats
        stats = processor.get_processing_stats(texts)
        
        # Process texts
        processed_texts = processor.process_texts_parallel(texts)
        df[f"{review_col}_processed"] = processed_texts
        
        stats['processing_applied'] = True
    else:
        stats = {'processing_applied': False}
    
    return df, detected_columns, stats

def validate_data_quality(df: pd.DataFrame, review_column: str) -> Dict[str, Any]:
    """Validate data quality for text processing"""
    if review_column not in df.columns:
        return {'valid': False, 'error': f'Column {review_column} not found'}
    
    texts = df[review_column].astype(str)
    
    quality_metrics = {
        'valid': True,
        'total_rows': len(df),
        'non_empty_texts': sum(1 for text in texts if text.strip()),
        'avg_text_length': texts.str.len().mean(),
        'min_text_length': texts.str.len().min(),
        'max_text_length': texts.str.len().max(),
        'duplicate_texts': texts.duplicated().sum(),
        'quality_score': 0
    }
    
    # Calculate quality score (0-100)
    non_empty_ratio = quality_metrics['non_empty_texts'] / quality_metrics['total_rows']
    avg_length_score = min(100, quality_metrics['avg_text_length'] / 50)  # 50 chars = 100 score
    duplicate_penalty = (quality_metrics['duplicate_texts'] / quality_metrics['total_rows']) * 20
    
    quality_metrics['quality_score'] = max(0, (non_empty_ratio * 60) + (avg_length_score * 40) - duplicate_penalty)
    
    return quality_metrics