import requests
from bs4 import BeautifulSoup
import json
import os

# Konfigurasi
FILE_NAME = 'data.json'
URL = "https://www.goodreads.com/series/119135-bumi"

def ambil_data_web():
    """Melakukan scraping data buku dari Goodreads Series."""
    print(f"\n🔍 Mencoba mengambil data dari: {URL}")
    
    # Header sangat penting agar tidak diblokir oleh Goodreads
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(URL, headers=headers)
        response.raise_for_status() 
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Goodreads menggunakan struktur table/div tertentu untuk list series
        # Kita mencari elemen buku di dalam list series
        books = soup.find_all('div', itemscope='', itemtype='http://schema.org/Book')
        
        extracted_data = []
        for book in books:
            try:
                # 1. Mengambil Judul
                judul_element = book.find('span', itemprop='name')
                judul = judul_element.text.strip() if judul_element else "Judul Tidak Diketahui"

                # 2. Mengambil Link & ID (Opsional dari URL)
                link_element = book.find('a', itemprop='url')
                id_buku = "Tidak Ada ID"
                if link_element and 'href' in link_element.attrs:
                    href = link_element['href']
                    # Mengambil ID unik dari URL Goodreads
                    id_buku = href.split('/')[-1]

                # 3. Mengambil Rating (Sebagai pengganti harga karena Goodreads bukan toko)
                rating_element = book.find('span', class_='minirating')
                rating = rating_element.text.strip() if rating_element else "No Rating"
                
                extracted_data.append({
                    "id": id_buku, 
                    "judul": judul,
                    "info": rating
                })
            except Exception as e:
                print(f"⚠️ Melewati satu buku karena error: {e}")
                continue
                
        return extracted_data
    except Exception as e:
        print(f"❌ Terjadi kesalahan saat scraping: {e}")
        return []

def simpan_ke_json(new_data):
    """Menyimpan data hasil scraping ke JSON."""
    if not new_data:
        print("❌ Tidak ada data baru yang ditemukan.")
        return 

    if not os.path.exists(FILE_NAME):
        with open(FILE_NAME, "w", encoding='utf-8') as f:
            json.dump([], f)

    try:
        with open(FILE_NAME, "r", encoding='utf-8') as f:
            existing_data = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        existing_data = []

    # Cek agar tidak duplikat berdasarkan judul
    existing_titles = {item.get('judul') for item in existing_data if isinstance(item, dict)}
    
    count_added = 0
    for item in new_data:
        if item['judul'] not in existing_titles:
            existing_data.append(item)
            count_added += 1

    with open(FILE_NAME, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, indent=4, ensure_ascii=False)
    
    print(f"✅ Selesai! Berhasil menyimpan {count_added} buku baru ke {FILE_NAME}.")

if __name__ == "__main__":
    print("🚀 Memulai proses scraping Goodreads...")
    hasil_scrape = ambil_data_web()
    if hasil_scrape:
        simpan_ke_json(hasil_scrape)