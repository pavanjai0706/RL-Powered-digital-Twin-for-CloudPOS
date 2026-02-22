#!/usr/bin/env python3
"""
Simple runner script for the dashboard
"""
import os
import sys
import webbrowser
from threading import Timer

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dashboard.app import app, socketio

def open_browser():
    """Open browser when dashboard starts"""
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened automatically")
    except:
        print("⚠ Could not open browser automatically")
        print("📱 Please open http://localhost:5000 manually")

if __name__ == '__main__':
    print("=" * 60)
    print("RL Digital Twin Dashboard")
    print("=" * 60)
    print("\nStarting dashboard server...")
    print("Dashboard will be available at: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("-" * 60)
    
    # Open browser after 2 seconds
    Timer(2, open_browser).start()
    
    # Run the application
    try:
        socketio.run(app, debug=True, port=5000, use_reloader=False)
    except KeyboardInterrupt:
        print("\n\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"\n\n❌ Error starting dashboard: {e}")
        print("Check if port 5000 is available or another dashboard is running")