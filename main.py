"""
TaskFlow - Main Entry Point
Grade 12 Computer Science Project

Usage:
    python main.py
"""

import sys
import os
import webbrowser
import threading
import time
import socket

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database
from app import app

import urllib.request

def check_taskflow_running(port=5000):
    """Checks if TaskFlow instance is already running on the given port."""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/auth/me")
        with urllib.request.urlopen(req, timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False

def is_port_in_use(port):
    """Check if the given port is already in use."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def find_available_port(start_port=5000):
    """Finds the next open port starting from start_port."""
    port = start_port
    while is_port_in_use(port) and port < start_port + 100:
        port += 1
    return port

def open_browser(url):
    """Waits for server to start, then opens the browser."""
    time.sleep(1.2)
    print(f"[*] Launching TaskFlow in your web browser: {url}")
    webbrowser.open(url)

def main():
    # Configure stdout for safe encoding on Windows consoles
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    target_url = "http://127.0.0.1:5000?login=1"

    # Check if TaskFlow is already active on port 5000
    if check_taskflow_running(5000):
        print("=" * 65)
        print("  [+] TASKFLOW - Already Running")
        print("=" * 65)
        print(f"[*] Directing to login page: {target_url}")
        webbrowser.open(target_url)
        return

    # 1. Initialize SQLite Database
    print("=" * 65)
    print("  [+] TASKFLOW - Python & SQLite Project")
    print("=" * 65)
    print("[*] Initializing SQLite database (taskflow.db)...")
    database.init_db()
    print("[+] Database is ready with pre-seeded demo records.")

    # 2. Determine Port
    port = find_available_port(5000)
    url = f"http://127.0.0.1:{port}?login=1"

    print(f"\n[*] Starting Flask application server...")
    print(f"[*] Local Server URL: {url}")
    print("\n" + "-" * 65)
    print("  DEMO CREDENTIALS:")
    print("  - Owner:   alex.morgan@taskflow.dev   /  Owner@2026!")
    print("  - Manager: priya.kapoor@taskflow.dev  /  Manager@2026!")
    print("  - Viewer:  sam.liu@taskflow.dev       /  Viewer@2026!")
    print("-" * 65)
    print("\n[+] Press Ctrl+C in this terminal to stop the server.\n")

    # 3. Open browser automatically in a background thread
    threading.Thread(target=open_browser, args=(url,), daemon=True).start()

    # 4. Start Flask Server
    app.run(host='127.0.0.1', port=port, debug=False)

if __name__ == '__main__':
    main()
