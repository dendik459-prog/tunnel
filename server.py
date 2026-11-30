#!/usr/bin/env python3
"""
WhatsApp SNI Tunnel Universal Proxy Server (SOCKS5 + HTTP CONNECT + Render Uyumlu)
"""

import os
import sys
import socket
import select
import threading
import http.server
import struct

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

def handle_socks5(client_socket, first_byte):
    """SOCKS5 Protokol İşleyicisi"""
    try:
        # El sıkışma (Handshake)
        nmethods = client_socket.recv(1)[0]
        methods = client_socket.recv(nmethods)
        client_socket.sendall(b"\x05\x00") # No Auth

        # İstek Alma (Request)
        version, cmd, _, address_type = client_socket.recv(4)
        if cmd != 1: # CONNECT
            client_socket.close()
            return

        if address_type == 1: # IPv4
            target_host = socket.inet_ntoa(client_socket.recv(4))
        elif address_type == 3: # Domain Name
            domain_len = client_socket.recv(1)[0]
            target_host = client_socket.recv(domain_len).decode('utf-8')
        elif address_type == 4: # IPv6
            target_host = socket.inet_ntop(socket.AF_INET6, client_socket.recv(16))
        else:
            client_socket.close()
            return

        target_port = struct.unpack('>H', client_socket.recv(2))[0]

        print(f"[+] SOCKS5 Tünel Yönlendirme: {target_host}:{target_port}")

        # Hedefe Bağlan
        target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_socket.settimeout(15)
        target_socket.connect((target_host, target_port))

        # Başarılı yanıt gönder (SOCKS5 Response)
        bind_address = target_socket.getsockname()
        bind_ip = socket.inet_aton(bind_address[0])
        bind_port = struct.pack('>H', bind_address[1])
        client_socket.sendall(b"\x05\x00\x00\x01" + bind_ip + bind_port)

        # Veri Aktarımı
        pipe_sockets(client_socket, target_socket)

    except Exception as e:
        print(f"[-] SOCKS5 Hata: {e}")
        try:
            client_socket.close()
        except Exception:
            pass

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        """HTTP CONNECT Tüneli"""
        try:
            host_port = self.path.split(':')
            target_host = host_port[0]
            target_port = int(host_port[1]) if len(host_port) > 1 else 443

            print(f"[+] HTTP CONNECT Tünel Yönlendirme: {target_host}:{target_port}")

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
            print(f"[-] HTTP CONNECT Hata: {e}")
            try:
                self.connection.close()
            except Exception:
                pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"WhatsApp SNI Proxy Server is running successfully!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

def raw_socket_listener(port):
    """Hem SOCKS5 hem HTTP isteklerini dinleyen hibrit soket sunucusu"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', port))
    server.listen(100)

    print(f"==================================================")
    print(f"🚀 Evrensel Proxy Sunucusu Başlatıldı (Port: {port})")
    print(f"==================================================")

    while True:
        try:
            client_soc, addr = server.accept()
            # İlk baytı kontrol et
            first_byte = client_soc.recv(1, socket.MSG_PEEK)
            if not first_byte:
                client_soc.close()
                continue

            if first_byte == b'\x05': # SOCKS5 Protokolü
                t = threading.Thread(target=handle_socks5, args=(client_soc, first_byte))
                t.daemon = True
                t.start()
            else: # HTTP / HTTPS / CONNECT Protokolü
                t = threading.Thread(target=http.server.HTTPServer(('0.0.0.0', port), ProxyHandler).finish_request, args=(client_soc, addr))
                t.daemon = True
                t.start()
        except Exception as e:
            print(f"[-] Sunucu Dinleme Hatası: {e}")

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 8080))
    raw_socket_listener(port)
