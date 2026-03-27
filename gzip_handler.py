import gzip
import os
import re


def create_gzip_folder():
    folder = "gzip_country_region_place_data"
    if not os.path.exists(folder):
        os.makedirs(folder)
    return folder


def sanitize_name(name: str) -> str:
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

    with gzip.open(file_path, "wb") as f:
        f.write(response_text.encode("utf-8"))

    return file_path