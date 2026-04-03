# Email Configuration - SendGrid SMTP
# Replace these values with your actual SendGrid credentials

# SendGrid Configuration (Recommended for production)
SMTP_SERVER = "smtp.sendgrid.net"
SMTP_PORT = 587
SENDER_EMAIL = "shaliha006@gmail.com"  # Replace with your verified sender email
SENDER_PASSWORD = " " # Replace with your SendGrid API Key

# How to get SendGrid API Key:
# 1. Sign up at https://sendgrid.com (free tier available)
# 2. Go to Settings → API Keys
# 3. Create API Key with "Mail Send" permissions
# 4. Copy the API key and paste it above as SENDER_PASSWORD
# 5. Verify your sender email in SendGrid dashboard

# Note: For SENDER_EMAIL, use a verified domain email or the email you verified in SendGrid
# Example: "reports@yourdomain.com" or "noreply@yourdomain.com"