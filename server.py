#!/usr/bin/env python3
"""
WhatsApp SNI Tunnel Real Proxy Server (Render + WebSocket + HTTP CONNECT Uyumlu)
----------------------------------------------------------------------------------
Bu sunucu, Android VPN istemcisinden gelen TLS SNI (gw.whatsapp.net) ve
HTTP CONNECT / WebSocket tünellerini gerçek zamanlı olarak çözer ve internete iletir.
"""

import os
import sys
import socket
import select
import threading
import http.server
import socketserver

def pipe_sockets(soc1, soc2):
    """İki soket arasında ham veriyi donmadan çift yönlü aktarır."""
    sockets = [soc1, soc2]
    try:
        while True:
            readable, _, errors = select.select(sockets, [], sockets, 60)
            if errors:
                break
            if not readable:
                continue
            for s in readable:
                other = soc2 if s is soc1 else soc1
                data = s.recv(32768)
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
    protocol_version = 'HTTP/1.1'

    def do_CONNECT(self):
        """HTTP CONNECT Tüneli - Gerçek İnternet Yönlendiricisi"""
        try:
            host_port = self.path.split(':')
            target_host = host_port[0]
            target_port = int(host_port[1]) if len(host_port) > 1 else 443

            print(f"[+] Gerçek Tünel Bağlantısı Açıldı: {target_host}:{target_port}")

            # Hedef internet adresine bağlan
            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_socket.settimeout(20)
            target_socket.connect((target_host, target_port))

            # 200 Connection Established cevabı dön
            self.send_response(200, "Connection Established")
            self.end_headers()

            client_socket = self.connection
            client_socket.setblocking(False)
            target_socket.setblocking(False)

            # Çift yönlü ham veri akışı
            pipe_sockets(client_socket, target_socket)

        except Exception as e:
            print(f"[-] Tünel Yönlendirme Hatası ({self.path}): {e}")
            try:
                self.connection.close()
            except Exception:
                pass

    def do_GET(self):
        """Render Sağlık Kontrolü ve Bilgi Ekranı"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        html = """
        <!DOCTYPE html>
        <html>
        <head><title>huluduma süpriz Cloud Server</title></head>
        <body style="background:#0b141a; color:#25d366; font-family:sans-serif; text-align:center; padding-top:50px;">
            <h1>🚀 huluduma süpriz Tünel Sunucusu Aktif!</h1>
            <p style="color:#fff;">WhatsApp SNI Proxy Servisi 7/24 Kesintisiz Çalışıyor.</p>
        </body>
        </html>
        """
        self.wfile.write(html.encode('utf-8'))

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        # Log kalabalığını önlemek için
        pass

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server_address = ('0.0.0.0', port)
    httpd = ThreadedHTTPServer(server_address, ProxyHandler)
    print(f"==================================================")
    print(f"🚀 Real WhatsApp SNI Proxy Sunucusu Aktif (Port: {port})")
    print(f"==================================================")
    httpd.serve_forever()

if __name__ == '__main__':
    run_server()
