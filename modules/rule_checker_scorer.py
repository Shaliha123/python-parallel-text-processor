"""
Rule Checker and Scorer Module
Scores in tasks at the same time.
Saves results in a simple database for getting back.
"""

import sqlite3
import pandas as pd
import numpy as np
from multiprocessing import Pool, cpu_count
from typing import List, Tuple, Dict, Any, Optional
import time
from datetime import datetime
import json

class SentimentRuleEngine:
    """Core sentiment scoring engine with configurable rules"""
    
    def __init__(self):
        self.positive_words = {
            "good", "excellent", "best", "premium", "sturdy", "durable",
            "strong", "solid", "worth", "affordable", "recommend",
            "perfect", "superb", "awesome", "amazing", "quality",
            "fast", "great", "love", "fantastic", "wonderful"
        }
        
        self.negative_words = {
            "bad", "poor", "worst", "defective", "broken", "damaged",
            "issue", "problem", "disappointed", "waste", "terrible", 
            "horrible", "awful", "useless", "hate", "disgusting"
        }
        
        self.intensifiers = {
            "very", "extremely", "really", "highly", "super", 
            "absolutely", "completely", "totally", "incredibly"
        }
        
        self.negations = {"not", "never", "no", "nothing", "nowhere", "nobody"}
        
        self.category_thresholds = {
            "Highly Recommended": 10,
            "Recommended": 5,
            "Average": 0,
            "Below Average": -1,
            "Not Recommended": -5
        }
    
    def calculate_sentiment_score(self, text: str, rating: Optional[int] = None) -> Tuple[float, str]:
        """Calculate sentiment score for a single text"""
        if not text or not isinstance(text, str):
            return 0.0, "Neutral"
        
        words = text.lower().split()
        score = 0.0
        
        # Process each word with context
        for i, word in enumerate(words):
            word_score = 0
            
            # Check for positive/negative words
            if word in self.positive_words:
                word_score = 2
            elif word in self.negative_words:
                word_score = -2
            
            # Apply intensifiers
            if i > 0 and words[i-1] in self.intensifiers:
                word_score *= 2
            
            # Apply negations
            if i > 0 and words[i-1] in self.negations:
                word_score *= -1
            
            score += word_score
        
        # Add rating influence with proper type handling
        if rating is not None:
            try:
                rating_val = float(rating)
                if rating_val >= 4:
                    score += 2
                elif rating_val <= 2:
                    score -= 2
            except (ValueError, TypeError):
                pass  # Skip invalid ratings
        
        # Determine category
        category = self.get_category_from_score(score)
        
        return score, category
    
    def get_category_from_score(self, score: float) -> str:
        """Convert score to category"""
        if score >= self.category_thresholds["Highly Recommended"]:
            return "Highly Recommended"
        elif score >= self.category_thresholds["Recommended"]:
            return "Recommended"
        elif score >= self.category_thresholds["Average"]:
            return "Average"
        elif score >= self.category_thresholds["Below Average"]:
            return "Below Average"
        else:
            return "Not Recommended"

class ParallelScorer:
    """Handles parallel sentiment scoring tasks"""
    
    def __init__(self, max_workers: Optional[int] = None):
        self.max_workers = max_workers or max(1, cpu_count() - 1)
        self.rule_engine = SentimentRuleEngine()
    
    def score_batch(self, batch_data: List[Tuple[str, Optional[int]]]) -> List[Tuple[float, str]]:
        """Score a batch of texts"""
        results = []
        for text, rating in batch_data:
            # Ensure text is string
            if not isinstance(text, str):
                text = str(text) if text is not None else ""
            
            # Handle rating conversion
            rating_val = None
            if rating is not None:
                try:
                    rating_val = float(rating)
                except (ValueError, TypeError):
                    rating_val = None
            
            score, category = self.rule_engine.calculate_sentiment_score(text, rating_val)
            results.append((score, category))
        return results
    
    def score_texts_parallel(self, texts: List[str], ratings: Optional[List[int]] = None, 
                           batch_size: int = 500) -> List[Tuple[float, str]]:
        """Score texts in parallel using multiprocessing"""
        if ratings is None:
            ratings = [None] * len(texts)
        
        # Ensure same length
        if len(texts) != len(ratings):
            ratings = ratings[:len(texts)] + [None] * (len(texts) - len(ratings))
        
        # Clean and prepare data
        clean_data = []
        for text, rating in zip(texts, ratings):
            # Clean text
            clean_text = str(text) if text is not None else ""
            
            # Clean rating
            clean_rating = None
            if rating is not None:
                try:
                    clean_rating = float(rating)
                except (ValueError, TypeError):
                    clean_rating = None
            
            clean_data.append((clean_text, clean_rating))
        
        # Use smaller batch size for better performance
        optimal_batch_size = min(batch_size, max(100, len(clean_data) // (self.max_workers * 2)))
        
        # Prepare data batches
        batches = [clean_data[i:i + optimal_batch_size] for i in range(0, len(clean_data), optimal_batch_size)]
        
        if len(texts) < 500:  # Sequential for small datasets
            return self.score_batch(clean_data)
        
        # Process batches in parallel
        try:
            with Pool(processes=self.max_workers) as pool:
                batch_results = pool.map(self.score_batch, batches)
            
            # Flatten results
            results = []
            for batch_result in batch_results:
                results.extend(batch_result)
            
            return results
        except Exception as e:
            # Fallback to sequential processing if multiprocessing fails
            return self.score_batch(clean_data)
    
    def get_scoring_stats(self, results: List[Tuple[float, str]]) -> Dict[str, Any]:
        """Get statistics from scoring results"""
        if not results:
            return {}
        
        scores = [result[0] for result in results]
        categories = [result[1] for result in results]
        
        category_counts = {}
        for category in categories:
            category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            'total_scored': len(results),
            'avg_score': np.mean(scores),
            'min_score': min(scores),
            'max_score': max(scores),
            'std_score': np.std(scores),
            'category_distribution': category_counts,
            'positive_ratio': sum(1 for s in scores if s > 0) / len(scores),
            'negative_ratio': sum(1 for s in scores if s < 0) / len(scores),
            'neutral_ratio': sum(1 for s in scores if s == 0) / len(scores)
        }

class DatabaseManager:
    """Handles database operations for storing and retrieving results"""
    
    def __init__(self, db_path: str = "sentiment_results.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Main results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sentiment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                processed_text TEXT,
                score REAL NOT NULL,
                category TEXT NOT NULL,
                rating INTEGER,
                processing_time REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                batch_id TEXT
            )
        """)
        
        # Processing batches table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS processing_batches (
                batch_id TEXT PRIMARY KEY,
                total_records INTEGER,
                processing_time REAL,
                avg_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_score ON sentiment_results(score)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON sentiment_results(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_batch ON sentiment_results(batch_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON sentiment_results(created_at)")
        
        conn.commit()
        conn.close()
    
    def save_results(self, df: pd.DataFrame, batch_id: Optional[str] = None, 
                    metadata: Optional[Dict] = None) -> str:
        """Save scoring results to database"""
        if batch_id is None:
            batch_id = f"batch_{int(time.time())}"
        
        conn = sqlite3.connect(self.db_path)
        
        try:
            # Save main results
            df_copy = df.copy()
            df_copy['batch_id'] = batch_id
            df_copy['created_at'] = datetime.now()
            
            df_copy.to_sql('sentiment_results', conn, if_exists='append', index=False)
            
            # Save batch metadata
            batch_data = {
                'batch_id': batch_id,
                'total_records': len(df),
                'processing_time': metadata.get('processing_time', 0) if metadata else 0,
                'avg_score': df['score'].mean() if 'score' in df.columns else 0,
                'created_at': datetime.now(),
                'metadata': json.dumps(metadata) if metadata else '{}'
            }
            
            pd.DataFrame([batch_data]).to_sql('processing_batches', conn, if_exists='append', index=False)
            
            conn.commit()
            return batch_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_results(self, batch_id: Optional[str] = None, limit: Optional[int] = None,
                   category_filter: Optional[List[str]] = None) -> pd.DataFrame:
        """Retrieve results from database"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM sentiment_results WHERE 1=1"
        params = []
        
        if batch_id:
            query += " AND batch_id = ?"
            params.append(batch_id)
        
        if category_filter:
            placeholders = ','.join(['?' for _ in category_filter])
            query += f" AND category IN ({placeholders})"
            params.extend(category_filter)
        
        query += " ORDER BY created_at DESC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return df
    
    def get_batch_info(self, batch_id: Optional[str] = None) -> pd.DataFrame:
        """Get batch processing information"""
        conn = sqlite3.connect(self.db_path)
        
        if batch_id:
            query = "SELECT * FROM processing_batches WHERE batch_id = ?"
            df = pd.read_sql_query(query, conn, params=[batch_id])
        else:
            query = "SELECT * FROM processing_batches ORDER BY created_at DESC"
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """Get overall database statistics"""
        conn = sqlite3.connect(self.db_path)
        
        # Basic counts
        total_records = pd.read_sql_query("SELECT COUNT(*) as count FROM sentiment_results", conn).iloc[0]['count']
        total_batches = pd.read_sql_query("SELECT COUNT(*) as count FROM processing_batches", conn).iloc[0]['count']
        
        if total_records == 0:
            conn.close()
            return {'total_records': 0, 'total_batches': 0}
        
        # Score statistics
        score_stats = pd.read_sql_query("""
            SELECT 
                AVG(score) as avg_score,
                MIN(score) as min_score,
                MAX(score) as max_score,
                COUNT(CASE WHEN score > 0 THEN 1 END) * 100.0 / COUNT(*) as positive_pct,
                COUNT(CASE WHEN score < 0 THEN 1 END) * 100.0 / COUNT(*) as negative_pct
            FROM sentiment_results
        """, conn).iloc[0]
        
        # Category distribution
        category_dist = pd.read_sql_query("""
            SELECT category, COUNT(*) as count 
            FROM sentiment_results 
            GROUP BY category
        """, conn)
        
        conn.close()
        
        return {
            'total_records': total_records,
            'total_batches': total_batches,
            'avg_score': score_stats['avg_score'],
            'min_score': score_stats['min_score'],
            'max_score': score_stats['max_score'],
            'positive_percentage': score_stats['positive_pct'],
            'negative_percentage': score_stats['negative_pct'],
            'category_distribution': dict(zip(category_dist['category'], category_dist['count']))
        }
    
    def clear_database(self):
        """Clear all data from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM sentiment_results")
        cursor.execute("DELETE FROM processing_batches")
        
        conn.commit()
        conn.close()

# Main interface functions
def score_and_save_texts(texts: List[str], ratings: Optional[List[int]] = None,
                        db_path: str = "sentiment_results.db", 
                        batch_size: int = 1000) -> Tuple[pd.DataFrame, str, Dict[str, Any]]:
    """
    Main function to score texts and save to database
    
    Returns:
        - DataFrame with results
        - Batch ID
        - Processing statistics
    """
    start_time = time.time()
    
    # Initialize components
    scorer = ParallelScorer()
    db_manager = DatabaseManager(db_path)
    
    # Score texts
    results = scorer.score_texts_parallel(texts, ratings, batch_size)
    
    # Create results DataFrame
    df_results = pd.DataFrame({
        'text': texts,
        'score': [r[0] for r in results],
        'category': [r[1] for r in results],
        'rating': ratings if ratings else [None] * len(texts),
        'processing_time': time.time() - start_time
    })
    
    # Get statistics
    stats = scorer.get_scoring_stats(results)
    stats['processing_time'] = time.time() - start_time
    
    # Save to database
    batch_id = db_manager.save_results(df_results, metadata=stats)
    
    return df_results, batch_id, stats

def load_results_from_db(db_path: str = "sentiment_results.db", 
                        batch_id: Optional[str] = None) -> pd.DataFrame:
    """Load results from database"""
    db_manager = DatabaseManager(db_path)
    return db_manager.get_results(batch_id=batch_id)