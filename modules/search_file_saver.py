"""
Search Checker and File Saver Module
Lets you search and save to csv files.
Sends email summaries of checks.
"""

import pandas as pd
import numpy as np
import sqlite3
import csv
import os
from typing import List, Dict, Any, Optional, Tuple
import re
from datetime import datetime, timedelta
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

class SearchEngine:
    """Handles searching and filtering of sentiment results"""
    
    def __init__(self, db_path: str = "sentiment_results.db"):
        self.db_path = db_path
    
    def search_by_text(self, search_term: str, case_sensitive: bool = False) -> pd.DataFrame:
        """Search results by text content"""
        conn = sqlite3.connect(self.db_path)
        
        if case_sensitive:
            query = "SELECT * FROM sentiment_results WHERE text LIKE ? ORDER BY created_at DESC"
            params = [f"%{search_term}%"]
        else:
            query = "SELECT * FROM sentiment_results WHERE LOWER(text) LIKE LOWER(?) ORDER BY created_at DESC"
            params = [f"%{search_term}%"]
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return df
    
    def search_by_score_range(self, min_score: float, max_score: float) -> pd.DataFrame:
        """Search results by score range"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT * FROM sentiment_results 
            WHERE score >= ? AND score <= ? 
            ORDER BY score DESC
        """
        
        df = pd.read_sql_query(query, conn, params=[min_score, max_score])
        conn.close()
        
        return df
    
    def search_by_category(self, categories: List[str]) -> pd.DataFrame:
        """Search results by categories"""
        conn = sqlite3.connect(self.db_path)
        
        placeholders = ','.join(['?' for _ in categories])
        query = f"""
            SELECT * FROM sentiment_results 
            WHERE category IN ({placeholders}) 
            ORDER BY created_at DESC
        """
        
        df = pd.read_sql_query(query, conn, params=categories)
        conn.close()
        
        return df
    
    def search_by_date_range(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Search results by date range"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT * FROM sentiment_results 
            WHERE created_at >= ? AND created_at <= ? 
            ORDER BY created_at DESC
        """
        
        df = pd.read_sql_query(query, conn, params=[start_date, end_date])
        conn.close()
        
        return df
    
    def advanced_search(self, filters: Dict[str, Any]) -> pd.DataFrame:
        """Perform advanced search with multiple filters"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM sentiment_results WHERE 1=1"
        params = []
        
        # Text search
        if 'text_search' in filters and filters['text_search']:
            query += " AND LOWER(text) LIKE LOWER(?)"
            params.append(f"%{filters['text_search']}%")
        
        # Score range
        if 'min_score' in filters:
            query += " AND score >= ?"
            params.append(filters['min_score'])
        
        if 'max_score' in filters:
            query += " AND score <= ?"
            params.append(filters['max_score'])
        
        # Categories
        if 'categories' in filters and filters['categories']:
            placeholders = ','.join(['?' for _ in filters['categories']])
            query += f" AND category IN ({placeholders})"
            params.extend(filters['categories'])
        
        # Date range
        if 'start_date' in filters:
            query += " AND created_at >= ?"
            params.append(filters['start_date'])
        
        if 'end_date' in filters:
            query += " AND created_at <= ?"
            params.append(filters['end_date'])
        
        # Batch ID
        if 'batch_id' in filters and filters['batch_id']:
            query += " AND batch_id = ?"
            params.append(filters['batch_id'])
        
        # Rating filter
        if 'rating' in filters and filters['rating']:
            query += " AND rating = ?"
            params.append(filters['rating'])
        
        query += " ORDER BY created_at DESC"
        
        # Limit results
        if 'limit' in filters and filters['limit']:
            query += " LIMIT ?"
            params.append(filters['limit'])
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        return df
    
    def get_top_results(self, top_n: int = 10, by_score: bool = True) -> pd.DataFrame:
        """Get top N results by score or date"""
        conn = sqlite3.connect(self.db_path)
        
        if by_score:
            query = "SELECT * FROM sentiment_results ORDER BY score DESC LIMIT ?"
        else:
            query = "SELECT * FROM sentiment_results ORDER BY created_at DESC LIMIT ?"
        
        df = pd.read_sql_query(query, conn, params=[top_n])
        conn.close()
        
        return df
    
    def get_bottom_results(self, bottom_n: int = 10) -> pd.DataFrame:
        """Get bottom N results by score"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM sentiment_results ORDER BY score ASC LIMIT ?"
        df = pd.read_sql_query(query, conn, params=[bottom_n])
        conn.close()
        
        return df

class FileExporter:
    """Handles exporting data to various file formats"""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.json', '.txt']
    
    def export_to_csv(self, df: pd.DataFrame, file_path: str, 
                     include_index: bool = False) -> bool:
        """Export DataFrame to CSV file"""
        try:
            df.to_csv(file_path, index=include_index, encoding='utf-8')
            return True
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return False
    
    def export_to_excel(self, df: pd.DataFrame, file_path: str, 
                       sheet_name: str = 'Results') -> bool:
        """Export DataFrame to Excel file"""
        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
            return True
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return False
    
    def export_to_json(self, df: pd.DataFrame, file_path: str) -> bool:
        """Export DataFrame to JSON file"""
        try:
            df.to_json(file_path, orient='records', indent=2)
            return True
        except Exception as e:
            print(f"Error exporting to JSON: {e}")
            return False
    
    def export_summary_report(self, df: pd.DataFrame, file_path: str) -> bool:
        """Export a summary report as text file"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("SENTIMENT ANALYSIS SUMMARY REPORT\n")
                f.write("=" * 50 + "\n\n")
                
                # Basic statistics
                f.write(f"Total Records: {len(df)}\n")
                f.write(f"Date Range: {df['created_at'].min()} to {df['created_at'].max()}\n\n")
                
                # Score statistics
                if 'score' in df.columns:
                    f.write("SCORE STATISTICS:\n")
                    f.write(f"Average Score: {df['score'].mean():.2f}\n")
                    f.write(f"Minimum Score: {df['score'].min():.2f}\n")
                    f.write(f"Maximum Score: {df['score'].max():.2f}\n")
                    f.write(f"Standard Deviation: {df['score'].std():.2f}\n\n")
                
                # Category distribution
                if 'category' in df.columns:
                    f.write("CATEGORY DISTRIBUTION:\n")
                    category_counts = df['category'].value_counts()
                    for category, count in category_counts.items():
                        percentage = (count / len(df)) * 100
                        f.write(f"{category}: {count} ({percentage:.1f}%)\n")
                    f.write("\n")
                
                # Top positive reviews
                if 'score' in df.columns and 'text' in df.columns:
                    f.write("TOP 5 POSITIVE REVIEWS:\n")
                    top_positive = df.nlargest(5, 'score')
                    for i, (_, row) in enumerate(top_positive.iterrows(), 1):
                        f.write(f"{i}. Score: {row['score']:.2f}\n")
                        f.write(f"   Text: {str(row['text'])[:100]}...\n\n")
                    
                    f.write("TOP 5 NEGATIVE REVIEWS:\n")
                    top_negative = df.nsmallest(5, 'score')
                    for i, (_, row) in enumerate(top_negative.iterrows(), 1):
                        f.write(f"{i}. Score: {row['score']:.2f}\n")
                        f.write(f"   Text: {str(row['text'])[:100]}...\n\n")
            
            return True
        except Exception as e:
            print(f"Error creating summary report: {e}")
            return False
    
    def auto_export(self, df: pd.DataFrame, base_filename: str, 
                   formats: List[str] = None) -> Dict[str, bool]:
        """Export to multiple formats automatically"""
        if formats is None:
            formats = ['csv', 'xlsx', 'json']
        
        results = {}
        base_name = os.path.splitext(base_filename)[0]
        
        for format_type in formats:
            file_path = f"{base_name}.{format_type}"
            
            if format_type == 'csv':
                results[format_type] = self.export_to_csv(df, file_path)
            elif format_type in ['xlsx', 'excel']:
                results[format_type] = self.export_to_excel(df, file_path)
            elif format_type == 'json':
                results[format_type] = self.export_to_json(df, file_path)
            elif format_type in ['txt', 'summary']:
                results[format_type] = self.export_summary_report(df, file_path)
        
        return results

class EmailSummaryService:
    """Handles sending email summaries of analysis results"""
    
    def __init__(self, smtp_server: str = "smtp.sendgrid.net", smtp_port: int = 587):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        
        # Try to load email configuration
        try:
            from email_config import SENDER_EMAIL, SENDER_PASSWORD
            self.sender_email = SENDER_EMAIL
            self.sender_password = SENDER_PASSWORD
        except ImportError:
            self.sender_email = "noreply@yourdomain.com"
            self.sender_password = "your_sendgrid_api_key"
    
    def create_summary_html(self, df: pd.DataFrame, search_filters: Dict[str, Any] = None) -> str:
        """Create HTML summary of results"""
        total_records = len(df)
        
        if total_records == 0:
            return "<p>No results found for the specified criteria.</p>"
        
        # Calculate statistics
        avg_score = df['score'].mean() if 'score' in df.columns else 0
        positive_count = len(df[df['score'] > 0]) if 'score' in df.columns else 0
        negative_count = len(df[df['score'] < 0]) if 'score' in df.columns else 0
        neutral_count = len(df[df['score'] == 0]) if 'score' in df.columns else 0
        
        positive_pct = (positive_count / total_records) * 100
        negative_pct = (negative_count / total_records) * 100
        neutral_pct = (neutral_count / total_records) * 100
        
        # Category distribution
        category_dist = df['category'].value_counts().to_dict() if 'category' in df.columns else {}
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f8f9fa; padding: 20px; border-radius: 5px; }}
                .stats {{ display: flex; justify-content: space-around; margin: 20px 0; }}
                .stat-box {{ text-align: center; padding: 15px; background-color: #e9ecef; border-radius: 5px; }}
                .category-list {{ margin: 10px 0; }}
                .filters {{ background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>Sentiment Analysis Summary Report</h2>
                <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="stats">
                <div class="stat-box">
                    <h3>{total_records:,}</h3>
                    <p>Total Records</p>
                </div>
                <div class="stat-box">
                    <h3>{avg_score:.2f}</h3>
                    <p>Average Score</p>
                </div>
                <div class="stat-box">
                    <h3>{positive_pct:.1f}%</h3>
                    <p>Positive</p>
                </div>
                <div class="stat-box">
                    <h3>{negative_pct:.1f}%</h3>
                    <p>Negative</p>
                </div>
            </div>
            
            <h3>Category Distribution:</h3>
            <div class="category-list">
        """
        
        for category, count in category_dist.items():
            percentage = (count / total_records) * 100
            html += f"<p><strong>{category}:</strong> {count:,} ({percentage:.1f}%)</p>"
        
        html += "</div>"
        
        # Add search filters if provided
        if search_filters:
            html += '<div class="filters"><h3>Applied Filters:</h3>'
            for key, value in search_filters.items():
                if value:
                    html += f"<p><strong>{key.replace('_', ' ').title()}:</strong> {value}</p>"
            html += "</div>"
        
        html += """
            <p><em>This is an automated report. Please do not reply to this email.</em></p>
        </body>
        </html>
        """
        
        return html
    
    def send_summary_email(self, recipient_email: str, df: pd.DataFrame, 
                          subject: str = "Sentiment Analysis Summary", 
                          search_filters: Dict[str, Any] = None,
                          attach_csv: bool = True) -> Tuple[bool, str]:
        """Send email summary with optional CSV attachment"""
        
        # Check if email is configured
        if self.sender_email == "noreply@yourdomain.com" or self.sender_password == "your_sendgrid_api_key":
            return False, "Email not configured. Please update email_config.py"
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = f"Sentiment Analyzer <{self.sender_email}>"
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            # Create HTML content
            html_content = self.create_summary_html(df, search_filters)
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Attach CSV if requested
            if attach_csv and not df.empty:
                csv_data = df.to_csv(index=False).encode('utf-8')
                csv_attachment = MIMEBase('application', 'octet-stream')
                csv_attachment.set_payload(csv_data)
                encoders.encode_base64(csv_attachment)
                csv_attachment.add_header(
                    'Content-Disposition',
                    'attachment; filename="sentiment_results.csv"'
                )
                msg.attach(csv_attachment)
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            text = msg.as_string()
            server.sendmail(self.sender_email, recipient_email, text)
            server.quit()
            
            return True, "Email sent successfully"
            
        except Exception as e:
            return False, f"Email error: {str(e)}"

# Main interface functions
def search_and_export(search_filters: Dict[str, Any], export_path: str, 
                     export_format: str = 'csv', db_path: str = "sentiment_results.db") -> Tuple[pd.DataFrame, bool]:
    """
    Search database and export results
    
    Returns:
        - DataFrame with search results
        - Boolean indicating export success
    """
    search_engine = SearchEngine(db_path)
    exporter = FileExporter()
    
    # Perform search
    df = search_engine.advanced_search(search_filters)
    
    # Export results
    if export_format.lower() == 'csv':
        success = exporter.export_to_csv(df, export_path)
    elif export_format.lower() in ['xlsx', 'excel']:
        success = exporter.export_to_excel(df, export_path)
    elif export_format.lower() == 'json':
        success = exporter.export_to_json(df, export_path)
    elif export_format.lower() in ['txt', 'summary']:
        success = exporter.export_summary_report(df, export_path)
    else:
        success = False
    
    return df, success

def send_search_summary(recipient_email: str, search_filters: Dict[str, Any], 
                       db_path: str = "sentiment_results.db") -> Tuple[bool, str]:
    """Send email summary of search results"""
    search_engine = SearchEngine(db_path)
    email_service = EmailSummaryService()
    
    # Get search results
    df = search_engine.advanced_search(search_filters)
    
    # Send email
    return email_service.send_summary_email(recipient_email, df, search_filters=search_filters)