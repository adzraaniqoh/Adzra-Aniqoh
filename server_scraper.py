import socket
import threading
import os
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs

# Konfigurasi
HOST = 'localhost'
PORT = 8081
DATA_FILE = 'data.json'
URL_SCRAPE = "https://www.goodreads.com/series/119135-bumi"

# ==========================================
# LOGIKA DATA (CRUD & SCRAPING)
# ==========================================

def load_data():
    """Membaca data dari file JSON"""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding='utf-8') as f:
            json.dump([], f)
        return []
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []

def save_data(data):
    """Menyimpan data ke file JSON"""
    with open(DATA_FILE, "w", encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def jalankan_scraping():
    """Melakukan scraping data buku dari Goodreads"""
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(URL_SCRAPE, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        books = soup.find_all('div', itemscope='', itemtype='http://schema.org/Book')
        
        new_data = []
        for book in books:
            judul = book.find('span', itemprop='name').text.strip()
            link_element = book.find('a', itemprop='url')
            id_buku = link_element['href'].split('/')[-1] if link_element else str(int(time.time()))
            rating = book.find('span', class_='minirating').text.strip() if book.find('span', class_='minirating') else "No Rating"
            new_data.append({"id": id_buku, "judul": judul, "info": rating})
                
        existing_data = load_data()
        existing_titles = {item.get('judul') for item in existing_data}
        count_added = 0
        for item in new_data:
            if item['judul'] not in existing_titles:
                existing_data.append(item)
                count_added += 1
        save_data(existing_data)
        return count_added
    except Exception as e:
        print(f"Error scraping: {e}")
        return -1

# ==========================================
# LOGIKA SERVER (PARSING & ROUTING)
# ==========================================

def parse_request(request_data):
    """Parsing request HTTP"""
    try:
        lines = request_data.split('\r\n')
        request_line = lines[0].split(' ')
        method = request_line[0]
        full_path = request_line[1]
        
        parsed_url = urlparse(full_path)
        path = parsed_url.path
        query_params = parse_qs(parsed_url.query)
        
        body = ""
        if "\r\n\r\n" in request_data:
            body = request_data.split("\r\n\r\n", 1)[1]
        
        return {'method': method, 'path': path, 'query': query_params, 'body': body}
    except: return None

def send_response(client_socket, content, status="200 OK"):
    """Mengirim response ke browser"""
    response = f"HTTP/1.1 {status}\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(content.encode('utf-8'))}\r\nConnection: close\r\n\r\n{content}"
    client_socket.sendall(response.encode('utf-8'))

def handle_client(client_socket, address):
    try:
        request_data = client_socket.recv(4096).decode('utf-8', errors='ignore')
        parsed = parse_request(request_data)
        if not parsed: return

        # --- ROUTING ---
        
        # 1. READ & HOME (Tabel + Form Tambah)
        if parsed['path'] == '/':
            data = load_data()
            rows = ""
            for b in data:
                rows += f"""
                <tr>
                    <td>{b['id']}</td>
                    <td>{b['judul']}</td>
                    <td>{b['info']}</td>
                    <td>
                        <a href="/edit-form?id={b['id']}">Edit</a> | 
                        <a href="/delete?id={b['id']}" onclick="return confirm('Hapus?')">Hapus</a>
                    </td>
                </tr>"""
            
            html = f"""
            <h1>Manajemen Buku (Socket CRUD)</h1>
            <a href="/scrape"><b>[ 🔄 Jalankan Scraping ]</b></a>
            <hr>
            <h3>Tambah Buku Manual</h3>
            <form action="/add" method="POST">
                <input type="text" name="judul" placeholder="Judul" required>
                <input type="text" name="info" placeholder="Info/Rating" required>
                <button type="submit">Tambah</button>
            </form>
            <table border="1" style="width:100%; margin-top:10px; border-collapse: collapse;">
                <tr style="background:#eee"><th>ID</th><th>Judul</th><th>Info</th><th>Aksi</th></tr>
                {rows if rows else "<tr><td colspan='4'>Data kosong</td></tr>"}
            </table>"""
            send_response(client_socket, html)

        # 2. CREATE (Proses Tambah)
        elif parsed['path'] == '/add' and parsed['method'] == 'POST':
            params = parse_qs(parsed['body'])
            new_item = {
                "id": f"MANUAL-{int(time.time())}", 
                "judul": params.get('judul', [''])[0], 
                "info": params.get('info', [''])[0]
            }
            data = load_data()
            data.append(new_item)
            save_data(data)
            send_response(client_socket, "<script>location.href='/';</script>")

        # 3. DELETE (Proses Hapus)
        elif parsed['path'] == '/delete':
            target_id = parsed['query'].get('id', [''])[0]
            data = load_data()
            data = [item for item in data if str(item.get('id')) != str(target_id)]
            save_data(data)
            send_response(client_socket, "<script>location.href='/';</script>")

        # 4. UPDATE (Form Edit)
        elif parsed['path'] == '/edit-form':
            target_id = parsed['query'].get('id', [''])[0]
            data = load_data()
            item = next((i for i in data if str(i['id']) == target_id), None)
            if item:
                html = f"""
                <h3>Edit Buku</h3>
                <form action="/update" method="POST">
                    <input type="hidden" name="id" value="{item['id']}">
                    Judul: <input type="text" name="judul" value="{item['judul']}"><br>
                    Info: <input type="text" name="info" value="{item['info']}"><br>
                    <button type="submit">Update</button>
                </form>"""
                send_response(client_socket, html)
            else: send_response(client_socket, "Data tidak ditemukan")

        # 5. UPDATE (Proses Simpan Edit)
        elif parsed['path'] == '/update' and parsed['method'] == 'POST':
            params = parse_qs(parsed['body'])
            target_id = params.get('id', [''])[0]
            data = load_data()
            for item in data:
                if str(item['id']) == target_id:
                    item['judul'] = params.get('judul', [''])[0]
                    item['info'] = params.get('info', [''])[0]
            save_data(data)
            send_response(client_socket, "<script>location.href='/';</script>")

        # 6. SCRAPE
        elif parsed['path'] == '/scrape':
            jml = jalankan_scraping()
            send_response(client_socket, f"<h2>Berhasil tambah {jml} buku!</h2><a href='/'>Kembali</a>")

        else:
            send_response(client_socket, "<h1>404 Not Found</h1>", "404 Not Found")

    except Exception as e: print(f"Error: {e}")
    finally: client_socket.close()

def run():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"Server CRUD + Scraper aktif di http://{HOST}:{PORT}")
    while True:
        client, addr = server.accept()
        threading.Thread(target=handle_client, args=(client, addr)).start()

if __name__ == "__main__":
    run()