import gzip
import os
import re
from threading import Lock

lock = Lock()

def create_gzip_folder():
    folder = "gzip_country_region_place_data"
    # exist_ok=True prevents error if multiple threads try to create it at once
    os.makedirs(folder, exist_ok=True) 
    return folder

def sanitize_name(name: str) -> str:
    if not name:
        return "unknown"
    name = name.strip().lower()
    name = re.sub(r'[^\w\s-]', '', name)   
    name = re.sub(r'[\s]+', '_', name)      
    return name

def generate_filename(country_name: str, region_name: str = None) -> str:
    base = sanitize_name(country_name)
    if region_name:
        base += "_" + sanitize_name(region_name)
    return base + ".gz"

def save_gzip(response_text: str, url: str, country_name: str, region_name: str = None) -> str:
    folder = create_gzip_folder()
    filename = generate_filename(country_name, region_name)
    file_path = os.path.join(folder, filename)

    # Writing in binary mode with utf-8 encoding
    try:
        with lock:
            with gzip.open(file_path, "wb") as f:
                f.write(response_text.encode("utf-8"))
    except Exception as e:
        print(f"Gzip save error for {filename}: {e}")

    return file_path