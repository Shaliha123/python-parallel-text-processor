"""
Text Storage Improver Module
Builds and keeps good lists.
Handles changes with little work.
"""

import json
import sqlite3
import pandas as pd
import numpy as np
from typing import Dict, List, Set, Any, Optional, Tuple
from datetime import datetime, timedelta
import os
import pickle
from collections import defaultdict, Counter
import threading
import time

class WordListManager:
    """Manages and optimizes sentiment word lists"""
    
    def __init__(self, storage_path: str = "word_lists.json"):
        self.storage_path = storage_path
        self.word_lists = {
            'positive': set(),
            'negative': set(),
            'intensifiers': set(),
            'negations': set()
        }
        self.word_performance = defaultdict(lambda: {'usage_count': 0, 'accuracy_score': 0.0})
        self.load_word_lists()
    
    def load_word_lists(self):
        """Load word lists from storage"""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                # Convert lists back to sets
                for category in self.word_lists.keys():
                    if category in data:
                        self.word_lists[category] = set(data[category])
                
                # Load performance data
                if 'performance' in data:
                    self.word_performance = defaultdict(lambda: {'usage_count': 0, 'accuracy_score': 0.0})
                    for word, perf in data['performance'].items():
                        self.word_performance[word] = perf
                        
            except Exception as e:
                print(f"Error loading word lists: {e}")
                self._initialize_default_lists()
        else:
            self._initialize_default_lists()
    
    def _initialize_default_lists(self):
        """Initialize with default word lists"""
        self.word_lists['positive'] = {
            "good", "excellent", "best", "premium", "sturdy", "durable",
            "strong", "solid", "worth", "affordable", "recommend",
            "perfect", "superb", "awesome", "amazing", "quality",
            "fast", "great", "love", "fantastic", "wonderful",
            "outstanding", "brilliant", "impressive", "satisfied"
        }
        
        self.word_lists['negative'] = {
            "bad", "poor", "worst", "defective", "broken", "damaged",
            "issue", "problem", "disappointed", "waste", "terrible", 
            "horrible", "awful", "useless", "hate", "disgusting",
            "faulty", "cheap", "flimsy", "unreliable", "frustrating"
        }
        
        self.word_lists['intensifiers'] = {
            "very", "extremely", "really", "highly", "super", 
            "absolutely", "completely", "totally", "incredibly",
            "exceptionally", "remarkably", "particularly"
        }
        
        self.word_lists['negations'] = {
            "not", "never", "no", "nothing", "nowhere", "nobody",
            "none", "neither", "nor", "hardly", "barely", "scarcely"
        }
    
    def save_word_lists(self):
        """Save word lists to storage"""
        try:
            data = {}
            
            # Convert sets to lists for JSON serialization
            for category, words in self.word_lists.items():
                data[category] = list(words)
            
            # Save performance data
            data['performance'] = dict(self.word_performance)
            data['last_updated'] = datetime.now().isoformat()
            
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"Error saving word lists: {e}")
    
    def add_words(self, category: str, words: List[str]) -> bool:
        """Add words to a specific category"""
        if category not in self.word_lists:
            return False
        
        for word in words:
            word = word.lower().strip()
            if word and len(word) > 1:  # Basic validation
                self.word_lists[category].add(word)
        
        self.save_word_lists()
        return True
    
    def remove_words(self, category: str, words: List[str]) -> bool:
        """Remove words from a specific category"""
        if category not in self.word_lists:
            return False
        
        for word in words:
            word = word.lower().strip()
            self.word_lists[category].discard(word)
        
        self.save_word_lists()
        return True
    
    def update_word_performance(self, word: str, correct_prediction: bool):
        """Update performance metrics for a word"""
        word = word.lower().strip()
        self.word_performance[word]['usage_count'] += 1
        
        # Update accuracy using running average
        current_accuracy = self.word_performance[word]['accuracy_score']
        usage_count = self.word_performance[word]['usage_count']
        
        if correct_prediction:
            new_accuracy = ((current_accuracy * (usage_count - 1)) + 1.0) / usage_count
        else:
            new_accuracy = (current_accuracy * (usage_count - 1)) / usage_count
        
        self.word_performance[word]['accuracy_score'] = new_accuracy
    
    def get_low_performance_words(self, threshold: float = 0.3, min_usage: int = 10) -> Dict[str, List[str]]:
        """Get words with low performance that might need review"""
        low_performance = defaultdict(list)
        
        for word, perf in self.word_performance.items():
            if (perf['usage_count'] >= min_usage and 
                perf['accuracy_score'] < threshold):
                
                # Find which category this word belongs to
                for category, words in self.word_lists.items():
                    if word in words:
                        low_performance[category].append(word)
                        break
        
        return dict(low_performance)
    
    def optimize_word_lists(self, min_accuracy: float = 0.5, min_usage: int = 20):
        """Remove poorly performing words automatically"""
        removed_words = defaultdict(list)
        
        for word, perf in list(self.word_performance.items()):
            if (perf['usage_count'] >= min_usage and 
                perf['accuracy_score'] < min_accuracy):
                
                # Remove from appropriate category
                for category, words in self.word_lists.items():
                    if word in words:
                        words.remove(word)
                        removed_words[category].append(word)
                        break
        
        if any(removed_words.values()):
            self.save_word_lists()
        
        return dict(removed_words)
    
    def suggest_new_words(self, texts: List[str], scores: List[float], 
                         min_frequency: int = 5) -> Dict[str, List[str]]:
        """Suggest new words based on text analysis"""
        # Analyze words in highly positive and negative texts
        positive_texts = [texts[i] for i, score in enumerate(scores) if score > 5]
        negative_texts = [texts[i] for i, score in enumerate(scores) if score < -5]
        
        # Count word frequencies
        positive_words = Counter()
        negative_words = Counter()
        
        for text in positive_texts:
            words = text.lower().split()
            for word in words:
                word = word.strip('.,!?";()[]{}')
                if len(word) > 2 and word not in self.word_lists['positive']:
                    positive_words[word] += 1
        
        for text in negative_texts:
            words = text.lower().split()
            for word in words:
                word = word.strip('.,!?";()[]{}')
                if len(word) > 2 and word not in self.word_lists['negative']:
                    negative_words[word] += 1
        
        suggestions = {
            'positive': [word for word, count in positive_words.most_common(20) 
                        if count >= min_frequency],
            'negative': [word for word, count in negative_words.most_common(20) 
                        if count >= min_frequency]
        }
        
        return suggestions

class CacheManager:
    """Manages caching for improved performance"""
    
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        self.memory_cache = {}
        self.cache_stats = {'hits': 0, 'misses': 0}
        self._ensure_cache_dir()
    
    def _ensure_cache_dir(self):
        """Ensure cache directory exists"""
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
    
    def _get_cache_path(self, key: str) -> str:
        """Get file path for cache key"""
        return os.path.join(self.cache_dir, f"{key}.pkl")
    
    def get(self, key: str, default=None):
        """Get item from cache"""
        # Check memory cache first
        if key in self.memory_cache:
            self.cache_stats['hits'] += 1
            return self.memory_cache[key]
        
        # Check disk cache
        cache_path = self._get_cache_path(key)
        if os.path.exists(cache_path):
            try:
                with open(cache_path, 'rb') as f:
                    data = pickle.load(f)
                    
                # Check if cache is still valid (24 hours)
                if datetime.now() - data['timestamp'] < timedelta(hours=24):
                    self.memory_cache[key] = data['value']
                    self.cache_stats['hits'] += 1
                    return data['value']
                else:
                    os.remove(cache_path)
            except Exception:
                pass
        
        self.cache_stats['misses'] += 1
        return default
    
    def set(self, key: str, value: Any, memory_only: bool = False):
        """Set item in cache"""
        # Store in memory
        self.memory_cache[key] = value
        
        # Store on disk unless memory_only
        if not memory_only:
            try:
                cache_data = {
                    'value': value,
                    'timestamp': datetime.now()
                }
                
                cache_path = self._get_cache_path(key)
                with open(cache_path, 'wb') as f:
                    pickle.dump(cache_data, f)
            except Exception as e:
                print(f"Error saving to disk cache: {e}")
    
    def clear(self, pattern: str = None):
        """Clear cache items"""
        if pattern is None:
            # Clear all
            self.memory_cache.clear()
            for file in os.listdir(self.cache_dir):
                if file.endswith('.pkl'):
                    os.remove(os.path.join(self.cache_dir, file))
        else:
            # Clear matching pattern
            keys_to_remove = [k for k in self.memory_cache.keys() if pattern in k]
            for key in keys_to_remove:
                del self.memory_cache[key]
            
            for file in os.listdir(self.cache_dir):
                if pattern in file and file.endswith('.pkl'):
                    os.remove(os.path.join(self.cache_dir, file))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.cache_stats['hits'] + self.cache_stats['misses']
        hit_rate = (self.cache_stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'hits': self.cache_stats['hits'],
            'misses': self.cache_stats['misses'],
            'hit_rate': hit_rate,
            'memory_items': len(self.memory_cache),
            'disk_items': len([f for f in os.listdir(self.cache_dir) if f.endswith('.pkl')])
        }

class DatabaseOptimizer:
    """Optimizes database performance and storage"""
    
    def __init__(self, db_path: str = "sentiment_results.db"):
        self.db_path = db_path
    
    def analyze_database(self) -> Dict[str, Any]:
        """Analyze database performance and storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get table sizes
        cursor.execute("SELECT COUNT(*) FROM sentiment_results")
        total_records = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM processing_batches")
        total_batches = cursor.fetchone()[0]
        
        # Get database file size
        db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        
        # Check for duplicate records
        cursor.execute("""
            SELECT COUNT(*) FROM (
                SELECT text, score, category, COUNT(*) as cnt 
                FROM sentiment_results 
                GROUP BY text, score, category 
                HAVING cnt > 1
            )
        """)
        duplicate_groups = cursor.fetchone()[0]
        
        # Check index usage
        cursor.execute("PRAGMA index_list(sentiment_results)")
        indexes = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_records': total_records,
            'total_batches': total_batches,
            'database_size_mb': db_size / (1024 * 1024),
            'duplicate_groups': duplicate_groups,
            'indexes_count': len(indexes),
            'avg_record_size': (db_size / total_records) if total_records > 0 else 0
        }
    
    def optimize_database(self) -> Dict[str, Any]:
        """Perform database optimization"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        optimization_results = {}
        
        # Remove duplicate records
        cursor.execute("""
            DELETE FROM sentiment_results 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM sentiment_results 
                GROUP BY text, score, category
            )
        """)
        duplicates_removed = cursor.rowcount
        optimization_results['duplicates_removed'] = duplicates_removed
        
        # Remove old records (older than 6 months)
        six_months_ago = datetime.now() - timedelta(days=180)
        cursor.execute("""
            DELETE FROM sentiment_results 
            WHERE created_at < ?
        """, (six_months_ago,))
        old_records_removed = cursor.rowcount
        optimization_results['old_records_removed'] = old_records_removed
        
        # Vacuum database to reclaim space
        cursor.execute("VACUUM")
        
        # Update statistics
        cursor.execute("ANALYZE")
        
        conn.commit()
        conn.close()
        
        optimization_results['optimization_completed'] = True
        return optimization_results
    
    def create_backup(self, backup_path: str = None) -> str:
        """Create database backup"""
        if backup_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"backup_sentiment_db_{timestamp}.db"
        
        try:
            # Simple file copy for SQLite
            import shutil
            shutil.copy2(self.db_path, backup_path)
            return backup_path
        except Exception as e:
            raise Exception(f"Backup failed: {e}")

class PerformanceMonitor:
    """Monitors and tracks system performance"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.start_times = {}
        self._lock = threading.Lock()
    
    def start_timer(self, operation: str):
        """Start timing an operation"""
        with self._lock:
            self.start_times[operation] = time.time()
    
    def end_timer(self, operation: str) -> float:
        """End timing and record duration"""
        with self._lock:
            if operation in self.start_times:
                duration = time.time() - self.start_times[operation]
                self.metrics[f"{operation}_duration"].append(duration)
                del self.start_times[operation]
                return duration
            return 0.0
    
    def record_metric(self, metric_name: str, value: float):
        """Record a custom metric"""
        with self._lock:
            self.metrics[metric_name].append(value)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary statistics"""
        with self._lock:
            summary = {}
            
            for metric_name, values in self.metrics.items():
                if values:
                    summary[metric_name] = {
                        'count': len(values),
                        'avg': np.mean(values),
                        'min': min(values),
                        'max': max(values),
                        'std': np.std(values) if len(values) > 1 else 0
                    }
            
            return summary
    
    def clear_metrics(self):
        """Clear all recorded metrics"""
        with self._lock:
            self.metrics.clear()
            self.start_times.clear()

# Main interface functions
def optimize_storage_system(db_path: str = "sentiment_results.db", 
                          word_lists_path: str = "word_lists.json") -> Dict[str, Any]:
    """
    Optimize the entire storage system
    
    Returns:
        Dictionary with optimization results
    """
    results = {}
    
    # Optimize word lists
    word_manager = WordListManager(word_lists_path)
    removed_words = word_manager.optimize_word_lists()
    results['word_optimization'] = {
        'removed_words': removed_words,
        'total_removed': sum(len(words) for words in removed_words.values())
    }
    
    # Optimize database
    db_optimizer = DatabaseOptimizer(db_path)
    db_results = db_optimizer.optimize_database()
    results['database_optimization'] = db_results
    
    # Clear old cache
    cache_manager = CacheManager()
    cache_manager.clear()
    results['cache_cleared'] = True
    
    return results

def get_system_health() -> Dict[str, Any]:
    """Get overall system health metrics"""
    # Database analysis
    db_optimizer = DatabaseOptimizer()
    db_analysis = db_optimizer.analyze_database()
    
    # Cache statistics
    cache_manager = CacheManager()
    cache_stats = cache_manager.get_stats()
    
    # Word list statistics
    word_manager = WordListManager()
    word_stats = {
        'positive_words': len(word_manager.word_lists['positive']),
        'negative_words': len(word_manager.word_lists['negative']),
        'intensifiers': len(word_manager.word_lists['intensifiers']),
        'negations': len(word_manager.word_lists['negations'])
    }
    
    return {
        'database': db_analysis,
        'cache': cache_stats,
        'word_lists': word_stats,
        'timestamp': datetime.now().isoformat()
    }