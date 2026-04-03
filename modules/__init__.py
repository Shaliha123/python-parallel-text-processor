"""
Main Module Interface
Integrates all modules and provides unified API
"""

from .text_breaker_loader import (
    TextBreaker, DataLoader, MultiTaskProcessor,
    load_and_process_file, validate_data_quality
)

from .rule_checker_scorer import (
    SentimentRuleEngine, ParallelScorer, DatabaseManager,
    score_and_save_texts, load_results_from_db
)

from .search_file_saver import (
    SearchEngine, FileExporter, EmailSummaryService,
    search_and_export, send_search_summary
)

from .text_storage_improver import (
    WordListManager, CacheManager, DatabaseOptimizer, PerformanceMonitor,
    optimize_storage_system, get_system_health
)

import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import time
from datetime import datetime

class SentimentAnalysisSystem:
    """Main system class that integrates all modules"""
    
    def __init__(self, db_path: str = "sentiment_results.db", 
                 word_lists_path: str = "word_lists.json",
                 cache_dir: str = "cache"):
        
        # Initialize all components
        self.text_breaker = TextBreaker()
        self.data_loader = DataLoader()
        self.multi_processor = MultiTaskProcessor()
        self.rule_engine = SentimentRuleEngine()
        self.parallel_scorer = ParallelScorer()
        self.db_manager = DatabaseManager(db_path)
        self.search_engine = SearchEngine(db_path)
        self.file_exporter = FileExporter()
        self.email_service = EmailSummaryService()
        self.word_manager = WordListManager(word_lists_path)
        self.cache_manager = CacheManager(cache_dir)
        self.db_optimizer = DatabaseOptimizer(db_path)
        self.performance_monitor = PerformanceMonitor()
        
        self.db_path = db_path
    
    def process_file_complete(self, file_path: str, sample_size: Optional[int] = None,
                            use_multiprocessing: bool = True, save_to_db: bool = True) -> Dict[str, Any]:
        """Complete file processing pipeline"""
        
        self.performance_monitor.start_timer("complete_processing")
        
        try:
            # Step 1: Load and process file
            self.performance_monitor.start_timer("file_loading")
            df, detected_columns, load_stats = load_and_process_file(
                file_path, sample_size, apply_filters=True
            )
            load_time = self.performance_monitor.end_timer("file_loading")
            
            # Step 2: Validate data quality
            review_column = detected_columns['review_column']
            quality_metrics = validate_data_quality(df, review_column)
            
            if not quality_metrics['valid']:
                return {
                    'success': False,
                    'error': quality_metrics['error'],
                    'processing_time': self.performance_monitor.end_timer("complete_processing")
                }
            
            # Step 3: Extract texts and ratings with proper type handling
            texts = df[review_column].astype(str).fillna("").tolist()
            
            rating_column = detected_columns.get('rating_column')
            ratings = None
            if rating_column and rating_column != 'None' and rating_column in df.columns:
                # Clean and convert ratings
                rating_series = df[rating_column].copy()
                
                # Convert to numeric, replacing non-numeric with NaN
                rating_series = pd.to_numeric(rating_series, errors='coerce')
                
                # Fill NaN with None and convert to list
                ratings = rating_series.where(pd.notna(rating_series), None).tolist()
            
            # Step 4: Score texts
            self.performance_monitor.start_timer("sentiment_scoring")
            if use_multiprocessing and len(texts) >= 1000:
                results = self.parallel_scorer.score_texts_parallel(texts, ratings)
            else:
                # Sequential processing with proper error handling
                results = []
                for i, text in enumerate(texts):
                    rating = ratings[i] if ratings and i < len(ratings) else None
                    try:
                        result = self.rule_engine.calculate_sentiment_score(text, rating)
                        results.append(result)
                    except Exception as e:
                        # Fallback for problematic records
                        results.append((0.0, "Neutral"))
            
            scoring_time = self.performance_monitor.end_timer("sentiment_scoring")
            
            # Step 5: Create results DataFrame
            df_results = df.copy()
            df_results['score'] = [r[0] for r in results]
            df_results['category'] = [r[1] for r in results]
            df_results['processing_time'] = scoring_time
            
            # Step 6: Save to database if requested
            batch_id = None
            db_save_time = 0
            if save_to_db:
                self.performance_monitor.start_timer("database_save")
                try:
                    batch_id = self.db_manager.save_results(df_results)
                    db_save_time = self.performance_monitor.end_timer("database_save")
                except Exception as e:
                    db_save_time = self.performance_monitor.end_timer("database_save")
                    # Continue without saving to database
                    pass
            
            # Step 7: Get scoring statistics
            scoring_stats = self.parallel_scorer.get_scoring_stats(results)
            
            total_time = self.performance_monitor.end_timer("complete_processing")
            
            return {
                'success': True,
                'batch_id': batch_id,
                'results_df': df_results,
                'detected_columns': detected_columns,
                'quality_metrics': quality_metrics,
                'scoring_stats': scoring_stats,
                'processing_times': {
                    'file_loading': load_time,
                    'sentiment_scoring': scoring_time,
                    'database_save': db_save_time,
                    'total_processing': total_time
                },
                'record_count': len(df_results)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'processing_time': self.performance_monitor.end_timer("complete_processing")
            }
    
    def search_and_analyze(self, search_filters: Dict[str, Any]) -> Dict[str, Any]:
        """Search database and provide analysis"""
        
        self.performance_monitor.start_timer("search_analysis")
        
        try:
            # Perform search
            df = self.search_engine.advanced_search(search_filters)
            
            if df.empty:
                return {
                    'success': True,
                    'results_df': df,
                    'analysis': {'message': 'No results found for the specified criteria'},
                    'search_time': self.performance_monitor.end_timer("search_analysis")
                }
            
            # Perform analysis
            analysis = {
                'total_records': len(df),
                'date_range': {
                    'start': df['created_at'].min(),
                    'end': df['created_at'].max()
                } if 'created_at' in df.columns else None,
                'score_statistics': {
                    'mean': df['score'].mean(),
                    'median': df['score'].median(),
                    'std': df['score'].std(),
                    'min': df['score'].min(),
                    'max': df['score'].max()
                } if 'score' in df.columns else None,
                'category_distribution': df['category'].value_counts().to_dict() if 'category' in df.columns else None,
                'sentiment_breakdown': {
                    'positive': len(df[df['score'] > 0]) if 'score' in df.columns else 0,
                    'negative': len(df[df['score'] < 0]) if 'score' in df.columns else 0,
                    'neutral': len(df[df['score'] == 0]) if 'score' in df.columns else 0
                } if 'score' in df.columns else None
            }
            
            search_time = self.performance_monitor.end_timer("search_analysis")
            
            return {
                'success': True,
                'results_df': df,
                'analysis': analysis,
                'search_time': search_time
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'search_time': self.performance_monitor.end_timer("search_analysis")
            }
    
    def export_results(self, df: pd.DataFrame, file_path: str, 
                      format_type: str = 'csv') -> Dict[str, Any]:
        """Export results to file"""
        
        try:
            if format_type.lower() == 'csv':
                success = self.file_exporter.export_to_csv(df, file_path)
            elif format_type.lower() in ['xlsx', 'excel']:
                success = self.file_exporter.export_to_excel(df, file_path)
            elif format_type.lower() == 'json':
                success = self.file_exporter.export_to_json(df, file_path)
            elif format_type.lower() in ['txt', 'summary']:
                success = self.file_exporter.export_summary_report(df, file_path)
            else:
                return {'success': False, 'error': f'Unsupported format: {format_type}'}
            
            return {
                'success': success,
                'file_path': file_path,
                'format': format_type,
                'record_count': len(df)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_email_report(self, recipient_email: str, df: pd.DataFrame, 
                         search_filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Send email report"""
        
        try:
            success, message = self.email_service.send_summary_email(
                recipient_email, df, search_filters=search_filters
            )
            
            return {
                'success': success,
                'message': message,
                'recipient': recipient_email,
                'record_count': len(df)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def optimize_system(self) -> Dict[str, Any]:
        """Optimize entire system performance"""
        
        try:
            # Optimize storage
            storage_results = optimize_storage_system(self.db_path)
            
            # Clear cache
            self.cache_manager.clear()
            
            # Get system health after optimization
            health_metrics = get_system_health()
            
            return {
                'success': True,
                'optimization_results': storage_results,
                'system_health': health_metrics,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        
        try:
            # Database statistics
            db_stats = self.db_manager.get_summary_stats()
            
            # Performance metrics
            performance_summary = self.performance_monitor.get_performance_summary()
            
            # Cache statistics
            cache_stats = self.cache_manager.get_stats()
            
            # System health
            health_metrics = get_system_health()
            
            return {
                'success': True,
                'database_stats': db_stats,
                'performance_metrics': performance_summary,
                'cache_stats': cache_stats,
                'system_health': health_metrics,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def manage_word_lists(self, action: str, category: str, words: List[str] = None) -> Dict[str, Any]:
        """Manage sentiment word lists"""
        
        try:
            if action == 'add' and words:
                success = self.word_manager.add_words(category, words)
                return {
                    'success': success,
                    'action': 'add',
                    'category': category,
                    'words_added': len(words) if success else 0
                }
            
            elif action == 'remove' and words:
                success = self.word_manager.remove_words(category, words)
                return {
                    'success': success,
                    'action': 'remove',
                    'category': category,
                    'words_removed': len(words) if success else 0
                }
            
            elif action == 'optimize':
                removed_words = self.word_manager.optimize_word_lists()
                return {
                    'success': True,
                    'action': 'optimize',
                    'removed_words': removed_words,
                    'total_removed': sum(len(words) for words in removed_words.values())
                }
            
            elif action == 'suggest':
                # This would require additional parameters for text analysis
                return {
                    'success': False,
                    'error': 'Suggest action requires text data for analysis'
                }
            
            else:
                return {
                    'success': False,
                    'error': f'Invalid action: {action}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

# Convenience functions for direct module usage
def quick_analyze_file(file_path: str, sample_size: Optional[int] = None) -> Dict[str, Any]:
    """Quick file analysis with default settings"""
    system = SentimentAnalysisSystem()
    return system.process_file_complete(file_path, sample_size)

def quick_search(search_filters: Dict[str, Any]) -> pd.DataFrame:
    """Quick database search"""
    system = SentimentAnalysisSystem()
    result = system.search_and_analyze(search_filters)
    return result.get('results_df', pd.DataFrame())

def quick_export(df: pd.DataFrame, file_path: str, format_type: str = 'csv') -> bool:
    """Quick export to file"""
    system = SentimentAnalysisSystem()
    result = system.export_results(df, file_path, format_type)
    return result.get('success', False)