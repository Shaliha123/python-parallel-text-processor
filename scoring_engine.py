# Compatibility layer for original scoring_engine interface
# Uses the modular backend while maintaining the original function signature

from modules.rule_checker_scorer import SentimentRuleEngine

# Create a global instance for performance
_engine = SentimentRuleEngine()

def calculate_product_score(review_text, product_name=None, rating=None):
    """
    Compatibility function for original scoring engine interface
    
    Args:
        review_text: The review text to analyze
        product_name: Product name (not used in current implementation)
        rating: Optional rating (1-5 stars)
    
    Returns:
        tuple: (score, category)
    """
    # Handle data type conversion for ratings
    rating_val = None
    if rating is not None:
        try:
            rating_val = float(rating)
        except (ValueError, TypeError):
            rating_val = None
    
    # Ensure text is string
    text = str(review_text) if review_text is not None else ""
    
    # Use the modular engine
    score, category = _engine.calculate_sentiment_score(text, rating_val)
    
    return score, category