import smtplib
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os

# Try to import email configuration
try:
    from email_config import SMTP_SERVER, SMTP_PORT, SENDER_EMAIL, SENDER_PASSWORD
except ImportError:
    # Default SendGrid configuration if email_config.py doesn't exist
    SMTP_SERVER = "smtp.sendgrid.net"
    SMTP_PORT = 587
    SENDER_EMAIL = "noreply@yourdomain.com"
    SENDER_PASSWORD = "your_sendgrid_api_key"

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def create_professional_email_template(total_reviews, avg_score, positive_pct, negative_pct, 
                                     score_min, score_max, processing_method="Standard Processing"):
    """Create professional HTML email template"""
    
    # Determine overall sentiment
    if positive_pct > 60:
        overall_sentiment = "Positive"
    elif negative_pct > 60:
        overall_sentiment = "Negative"
    else:
        overall_sentiment = "Mixed"
    
    # Determine top category
    if positive_pct > negative_pct:
        top_category = "Positive Reviews"
    else:
        top_category = "Negative Reviews"
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f8f9fa;
            }}
            .header {{
                background: linear-gradient(135deg, #FF9900, #FF6B00);
                color: white;
                padding: 30px;
                text-align: center;
                border-radius: 10px 10px 0 0;
                margin-bottom: 0;
            }}
            .header h1 {{
                margin: 0;
                font-size: 28px;
                font-weight: 600;
            }}
            .header p {{
                margin: 10px 0 0 0;
                font-size: 16px;
                opacity: 0.9;
            }}
            .content {{
                background: white;
                padding: 40px;
                border-radius: 0 0 10px 10px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }}
            .greeting {{
                font-size: 16px;
                margin-bottom: 25px;
                color: #555;
            }}
            .summary-section {{
                background: #f8f9fa;
                padding: 25px;
                border-radius: 8px;
                margin: 25px 0;
                border-left: 4px solid #FF9900;
            }}
            .summary-title {{
                font-size: 20px;
                font-weight: 600;
                color: #333;
                margin-bottom: 20px;
            }}
            .metrics {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin: 20px 0;
            }}
            .metric-card {{
                background: white;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                border-top: 3px solid #FF9900;
            }}
            .metric-value {{
                font-size: 24px;
                font-weight: bold;
                color: #FF9900;
                margin-bottom: 5px;
            }}
            .metric-label {{
                font-size: 14px;
                color: #666;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            .insights-section {{
                margin: 30px 0;
            }}
            .insight-item {{
                margin: 12px 0;
                padding: 12px 0;
                border-bottom: 1px solid #eee;
            }}
            .insight-label {{
                font-weight: 600;
                color: #333;
                display: inline-block;
                width: 150px;
            }}
            .insight-value {{
                color: #666;
            }}
            .attachments-section {{
                background: #e8f4fd;
                padding: 25px;
                border-radius: 8px;
                margin: 25px 0;
                border-left: 4px solid #007bff;
            }}
            .attachment-item {{
                margin: 10px 0;
                padding: 10px 0;
            }}
            .attachment-name {{
                font-weight: 600;
                color: #007bff;
            }}
            .attachment-desc {{
                color: #666;
                font-size: 14px;
                margin-left: 20px;
            }}
            .usage-section {{
                background: #f0f8f0;
                padding: 25px;
                border-radius: 8px;
                margin: 25px 0;
                border-left: 4px solid #28a745;
            }}
            .footer {{
                margin-top: 40px;
                padding-top: 25px;
                border-top: 2px solid #eee;
                text-align: center;
                color: #666;
            }}
            .company-info {{
                font-size: 16px;
                font-weight: 600;
                color: #333;
                margin-bottom: 10px;
            }}
            .tagline {{
                font-size: 14px;
                color: #666;
                margin-bottom: 15px;
            }}
            .disclaimer {{
                font-size: 12px;
                color: #999;
                margin-top: 20px;
            }}
            .professional-note {{
                background: #fff3cd;
                border: 1px solid #ffeaa7;
                border-radius: 6px;
                padding: 15px;
                margin: 20px 0;
                color: #856404;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Amazon Review Analysis Report</h1>
            <p>Professional Sentiment Analysis Results</p>
        </div>
        
        <div class="content">
            <div class="greeting">
                <strong>Dear Valued User,</strong><br><br>
                We are pleased to provide you with your comprehensive Amazon Review Sentiment Analysis Report. 
                Our advanced AI-powered system has processed your dataset and generated detailed insights to help 
                you understand customer sentiment patterns.
            </div>
            
            <div class="summary-section">
                <div class="summary-title">Analysis Summary</div>
                <div class="metrics">
                    <div class="metric-card">
                        <div class="metric-value">{total_reviews:,}</div>
                        <div class="metric-label">Total Reviews</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{avg_score:.2f}</div>
                        <div class="metric-label">Average Score</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{positive_pct:.1f}%</div>
                        <div class="metric-label">Positive Reviews</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{negative_pct:.1f}%</div>
                        <div class="metric-label">Negative Reviews</div>
                    </div>
                </div>
            </div>
            
            <div class="insights-section">
                <div class="summary-title">Key Insights</div>
                <div class="insight-item">
                    <span class="insight-label">Overall Sentiment:</span>
                    <span class="insight-value">{overall_sentiment} - Based on {total_reviews:,} customer reviews</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Top Category:</span>
                    <span class="insight-value">{top_category} represents the largest segment</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Score Range:</span>
                    <span class="insight-value">{score_min:.0f} to {score_max:.0f} points</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Processing Method:</span>
                    <span class="insight-value">{processing_method} for maximum efficiency</span>
                </div>
            </div>
            
            <div class="attachments-section">
                <div class="summary-title">Report Contents</div>
                <p>This email includes the following attachments:</p>
                
                <div class="attachment-item">
                    <div class="attachment-name">review_report.csv</div>
                    <div class="attachment-desc">Complete dataset with sentiment scores</div>
                </div>
                <div class="attachment-item">
                    <div class="attachment-name">category_chart.png</div>
                    <div class="attachment-desc">Sentiment category distribution</div>
                </div>
                <div class="attachment-item">
                    <div class="attachment-name">score_chart.png</div>
                    <div class="attachment-desc">Score distribution histogram</div>
                </div>
            </div>
            
            <div class="usage-section">
                <div class="summary-title">How to Use This Report</div>
                <div class="insight-item">
                    <span class="insight-label">CSV Data:</span>
                    <span class="insight-value">Import into Excel or any data analysis tool for detailed exploration</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Charts:</span>
                    <span class="insight-value">Use the visual charts for presentations and quick insights</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Sentiment Scores:</span>
                    <span class="insight-value">Higher scores indicate more positive sentiment</span>
                </div>
                <div class="insight-item">
                    <span class="insight-label">Categories:</span>
                    <span class="insight-value">Reviews are classified into 5 sentiment categories for easy analysis</span>
                </div>
            </div>
            
            <div class="professional-note">
                <strong>Need Help?</strong> Our sentiment analysis uses advanced lexicon-based algorithms with context awareness, 
                including negation handling, intensifiers, and rating correlation for maximum accuracy.
                <br><br>
                For questions about this report or to process additional datasets, please contact our support team.
            </div>
        </div>
        
        <div class="footer">
            <div class="company-info">Amazon Review Sentiment Analyzer</div>
            <div class="tagline">Enterprise-grade sentiment analysis platform | Powered by AI & Machine Learning</div>
            <div class="disclaimer">
                This report was generated automatically. Please do not reply to this email.
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_template

def send_report_email(recipient_email, csv_data, chart1_path=None, chart2_path=None, 
                     total_reviews=0, avg_score=0, positive_pct=0, negative_pct=0,
                     score_min=0, score_max=0):
    """Send professional email report using configured SMTP"""
    
    # Check if email is configured
    if SENDER_EMAIL == "noreply@yourdomain.com" or SENDER_PASSWORD == "your_sendgrid_api_key":
        return False, "Email not configured. Please update email_config.py with your SendGrid credentials."
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['From'] = f"Amazon Review Analyzer <{SENDER_EMAIL}>"
        msg['To'] = recipient_email
        msg['Subject'] = "Amazon Review Analysis Report - Sentiment Insights Delivered"
        
        # Create HTML content
        html_content = create_professional_email_template(
            total_reviews, avg_score, positive_pct, negative_pct,
            score_min, score_max, "Optimized Processing"
        )
        
        # Attach HTML content
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Attach CSV file
        csv_attachment = MIMEBase('application', 'octet-stream')
        csv_attachment.set_payload(csv_data)
        encoders.encode_base64(csv_attachment)
        csv_attachment.add_header(
            'Content-Disposition',
            'attachment; filename="review_report.csv"'
        )
        msg.attach(csv_attachment)
        
        # Attach chart images if they exist
        if chart1_path and os.path.exists(chart1_path):
            with open(chart1_path, "rb") as attachment:
                chart1_part = MIMEBase('application', 'octet-stream')
                chart1_part.set_payload(attachment.read())
                encoders.encode_base64(chart1_part)
                chart1_part.add_header(
                    'Content-Disposition',
                    'attachment; filename="category_chart.png"'
                )
                msg.attach(chart1_part)
        
        if chart2_path and os.path.exists(chart2_path):
            with open(chart2_path, "rb") as attachment:
                chart2_part = MIMEBase('application', 'octet-stream')
                chart2_part.set_payload(attachment.read())
                encoders.encode_base64(chart2_part)
                chart2_part.add_header(
                    'Content-Disposition',
                    'attachment; filename="score_chart.png"'
                )
                msg.attach(chart2_part)
        
        # Send email
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        text = msg.as_string()
        server.sendmail(SENDER_EMAIL, recipient_email, text)
        server.quit()
        
        return True, "Email sent successfully"
        
    except smtplib.SMTPAuthenticationError:
        return False, "SendGrid authentication failed. Please check your API key in email_config.py"
    except smtplib.SMTPRecipientsRefused:
        return False, "Invalid recipient email address."
    except smtplib.SMTPServerDisconnected:
        return False, "SMTP server connection failed. Check your internet connection."
    except smtplib.SMTPConnectError:
        return False, "Could not connect to SMTP server. Check server settings."
    except Exception as e:
        return False, f"Email error: {str(e)}"