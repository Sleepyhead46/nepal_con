import http.server
import socketserver
import webbrowser
import os
from pathlib import Path

# Set the directory containing the HTML file
PORT = 3000
DIRECTORY = Path(__file__).parent

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    
    def end_headers(self):
        # Add CORS headers to allow cross-origin requests
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

if __name__ == "__main__":
    print(f"Starting frontend server on port {PORT}...")
    print(f"Serving files from: {DIRECTORY}")
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Frontend available at: http://localhost:{PORT}/frontend.html")
        print("Press Ctrl+C to stop the server")
        
        # Try to open the browser automatically
        try:
            webbrowser.open(f'http://localhost:{PORT}/frontend.html')
        except:
            pass
            
        httpd.serve_forever()