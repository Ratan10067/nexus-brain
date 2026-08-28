"""
NexusBrain — One-Time Google Account Authentication Script.

Run this script to log in with your Google Account and grant Calendar & Gmail permissions.
"""

from app.services.google_service import google_service

if __name__ == "__main__":
    print("==================================================")
    print("🔑 NexusBrain Google Calendar & Gmail Setup")
    print("==================================================")
    
    if not google_service.has_credentials_file():
        print("❌ Error: 'credentials.json' not found in backend/ directory.")
        print("👉 Please place your Google OAuth credentials.json file in:")
        print("   /Users/pawan/Desktop/nexus-brain/backend/credentials.json")
    else:
        print("🌐 Opening Google Login in your browser...")
        success = google_service.authenticate_desktop()
        if success:
            print("✅ Successfully authenticated!")
            print("📅 Google Calendar & ✉️ Gmail are now live in NexusBrain!")
        else:
            print("❌ Authentication was cancelled or failed.")
