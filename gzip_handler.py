import gzip
import os
import hashlib


def create_gzip_folder():
    folder = "gzip_data"
    if not os.path.exists(folder):
        os.makedirs(folder)
    return folder


def generate_filename(url):
    return hashlib.md5(url.encode()).hexdigest() + ".gz"


def save_gzip(response_text, url):
    folder = create_gzip_folder()
    filename = generate_filename(url)
    file_path = os.path.join(folder, filename)

    with gzip.open(file_path, "wb") as f:
        f.write(response_text.encode("utf-8"))

    return file_path