#!/usr/bin/env python3
"""
WhatsApp SNI Tunnel Cloud Proxy Server (Render / Koyeb / Local Uyumlu)
"""

import os
import socket
import select
import threading
import http.server
import socketserver
import urllib.parse

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        """HTTPS / CONNECT tünel isteklerini karşılar (Render ve bulut sunucular için uyumlu)."""
        host_port = self.path.split(':')
        target_host = host_port[0]
        target_port = int(host_port[1]) if len(host_port) > 1 else 443

        print(f"[+] Bulut Tünel Bağlantı İsteği: {target_host}:{target_port}")

        try:
            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_socket.settimeout(15)
            target_socket.connect((target_host, target_port))

            self.send_response(200, "Connection Established")
            self.end_headers()

            client_socket = self.connection
            client_socket.setblocking(False)
            target_socket.setblocking(False)

            sockets = [client_socket, target_socket]
            while True:
                readable, _, errors = select.select(sockets, [], sockets, 30)
                if errors:
                    break
                if not readable:
                    continue
                for s in readable:
                    other = target_socket if s is client_socket else client_socket
                    data = s.recv(16384)
                    if not data:
                        return
                    other.sendall(data)

        except Exception as e:
            print(f"[-] Tünel Hata ({target_host}): {e}")
        finally:
            try:
                target_socket.close()
            except Exception:
                pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"WhatsApp SNI Tunnel Proxy Server is running successfully!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server_address = ('0.0.0.0', port)
    httpd = http.server.HTTPServer(server_address, ProxyHandler)
    print(f"==================================================")
    print(f"🚀 Bulut Proxy Sunucusu Başlatıldı (Port: {port})")
    print(f"==================================================")
    httpd.serve_forever()

if __name__ == '__main__':
    run_server()
