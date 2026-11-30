#!/usr/bin/env python3
"""
WhatsApp SNI Tunnel Cloud Proxy Server (Render + HTTP CONNECT + SOCKS Uyumlu)
"""

import os
import socket
import select
import threading
import http.server
import socketserver

def pipe_sockets(soc1, soc2):
    """İki soket arasında çift yönlü veri aktarımı sağlar."""
    sockets = [soc1, soc2]
    try:
        while True:
            readable, _, errors = select.select(sockets, [], sockets, 30)
            if errors:
                break
            if not readable:
                continue
            for s in readable:
                other = soc2 if s is soc1 else soc1
                data = s.recv(16384)
                if not data:
                    return
                other.sendall(data)
    except Exception:
        pass
    finally:
        try:
            soc1.close()
        except Exception:
            pass
        try:
            soc2.close()
        except Exception:
            pass

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        """HTTPS / CONNECT tünel isteklerini karşılar"""
        try:
            host_port = self.path.split(':')
            target_host = host_port[0]
            target_port = int(host_port[1]) if len(host_port) > 1 else 443

            print(f"[+] Bulut Tünel Bağlantı İsteği: {target_host}:{target_port}")

            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_socket.settimeout(15)
            target_socket.connect((target_host, target_port))

            self.send_response(200, "Connection Established")
            self.end_headers()

            client_socket = self.connection
            client_socket.setblocking(False)
            target_socket.setblocking(False)

            pipe_sockets(client_socket, target_socket)

        except Exception as e:
            print(f"[-] Tünel Hata ({self.path}): {e}")
            try:
                self.connection.close()
            except Exception:
                pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"WhatsApp SNI Tunnel Proxy Server is running successfully!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """Çok izlekli (Multi-threaded) HTTP Proxy Sunucusu"""
    daemon_threads = True

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server_address = ('0.0.0.0', port)
    httpd = ThreadedHTTPServer(server_address, ProxyHandler)
    print(f"==================================================")
    print(f"🚀 Bulut Proxy Sunucusu Başlatıldı (Port: {port})")
    print(f"==================================================")
    httpd.serve_forever()

if __name__ == '__main__':
    run_server()
