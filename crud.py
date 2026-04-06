import json
import os
import time

DATA_FILE = "data.json"

def inisialisasi_file():
    """Memastikan file JSON selalu ada sebelum dibaca/ditulis."""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding='utf-8') as f:
            json.dump([], f)

def load_data():
    inisialisasi_file()
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_data(data):
    with open(DATA_FILE, "w", encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def tambah_item(judul, harga):
    data = load_data()
    new_id = f"MANUAL-{int(time.time())}" # ID unik agar tidak bentrok dengan hasil scraping
    data.append({"id": new_id, "judul": judul, "harga": str(harga)})
    save_data(data)
    print(f"✅ Item '{judul}' berhasil ditambahkan dengan ID {new_id}.")

def lihat_semua():
    data = load_data()
    if not data:
        print("📭 Tidak ada data di dalam file.")
        return
    print("\n--- DAFTAR BUKU ---")
    for idx, item in enumerate(data, start=1):
        print(f"{idx}. [ID: {item.get('id', 'N/A')}] {item.get('judul', 'Tanpa Judul')} - {item.get('harga', 'Tanpa Harga')}")

def update_item(item_id, judul_baru, harga_baru):
    data = load_data()
    for item in data:
        if str(item.get("id")) == str(item_id):
            item["judul"] = judul_baru
            item["harga"] = str(harga_baru)
            save_data(data)
            print(f"✅ Data dengan ID {item_id} berhasil diupdate.")
            return
    print("❌ ID tidak ditemukan.")

def hapus_item(item_id):
    data = load_data()
    new_data = [item for item in data if str(item.get("id")) != str(item_id)]
    
    if len(new_data) < len(data):
        save_data(new_data)
        print(f"🗑️ ID {item_id} berhasil dihapus.")
    else:
        print("❌ ID tidak ditemukan.")

def menu():
    inisialisasi_file()
    while True:
        print("\n=== MENU MANAJEMEN BUKU ===")
        print("1. Tambah buku manual")
        print("2. Lihat semua buku")
        print("3. Update data buku")
        print("4. Hapus buku")
        print("5. Keluar")
        
        pilih = input("Masukkan pilihan (1-5): ")
        
        if pilih == "1":
            judul = input("Judul Buku: ")
            harga = input("Harga (misal: Rp 50.000): ")
            tambah_item(judul, harga)
        elif pilih == "2":
            lihat_semua()
        elif pilih == "3":
            item_id = input("Masukkan ID buku yang ingin diupdate: ")
            judul = input("Judul baru: ")
            harga = input("Harga baru: ")
            update_item(item_id, judul, harga)
        elif pilih == "4":
            item_id = input("Masukkan ID buku yang ingin dihapus: ")
            hapus_item(item_id)
        elif pilih == "5":
            print("👋 Keluar dari program. Sampai jumpa!")
            break
        else:
            print("⚠️ Pilihan tidak valid. Silakan coba lagi.")

if __name__ == "__main__":
    menu()