#!/usr/bin/env python3
"""
Simple webhook receiver to test what the PDF service sends.
Run this on a different port (e.g., 5001) to receive webhook notifications.
"""

from flask import Flask, request, jsonify
import json
from datetime import datetime

app = Flask(__name__)

@app.route('/webhook', methods=['POST'])
def receive_webhook():
    """Receive and log webhook data from PDF service"""
    try:
        # Get the raw data
        raw_data = request.get_data(as_text=True)
        json_data = request.get_json()
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"\n{'='*60}")
        print(f"WEBHOOK RECEIVED at {timestamp}")
        print(f"{'='*60}")
        print(f"Headers: {dict(request.headers)}")
        print(f"Content-Type: {request.content_type}")
        print(f"Method: {request.method}")
        print(f"URL: {request.url}")
        print(f"\nRaw Data:")
        print(raw_data)
        print(f"\nParsed JSON:")
        print(json.dumps(json_data, indent=2) if json_data else "No JSON data")
        print(f"{'='*60}\n")
        
        # Log to file as well
        with open('webhook_log.txt', 'a') as f:
            f.write(f"\n{timestamp} - Webhook received:\n")
            f.write(f"Headers: {dict(request.headers)}\n")
            f.write(f"Data: {raw_data}\n")
            f.write("-" * 40 + "\n")
        
        return jsonify({
            "status": "received",
            "timestamp": timestamp,
            "message": "Webhook data logged successfully"
        }), 200
        
    except Exception as e:
        print(f"Error processing webhook: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "Webhook Receiver",
        "timestamp": datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("Starting webhook receiver on http://localhost:5001")
    print("Webhook endpoint: http://localhost:5001/webhook")
    print("Health check: http://localhost:5001/health")
    print("Logs will be saved to webhook_log.txt")
    print("-" * 50)
    
    app.run(host='0.0.0.0', port=5001, debug=True)
