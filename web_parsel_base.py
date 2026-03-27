from concurrent.futures import ThreadPoolExecutor, as_completed
from lxml import html
import requests
from db_configration import *
from urllib.parse import urljoin
from gzip_handler import save_gzip
from threading import Lock

cookies = {
    'ccsid': '863-3766441-2188567',
    'locale': 'en',
    '_session_id2': '55d40074416a6a9eb0976667fcfdfbc9',
    'blocking_sign_in_interstitial': 'true',
}

headers = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'accept-language': 'en-US,en;q=0.9',
    'cache-control': 'no-cache',
    'pragma': 'no-cache',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36',
}

visited_urls = set()
region_set = set()
place_set = set()

lock = Lock()

def data_extract_rec():
    session = requests.Session()
    based_url = "https://worldpostalcode.com"
    response = session.get(based_url + "/", headers=headers, cookies=cookies)
    tree = html.fromstring(response.text)
    urls_contry = []

    for country in tree.xpath('//div[contains(@class,"regions")]//a'):
        country_url_data = country.xpath('string(./@href)')
        country_url = based_url + country_url_data
        filter_country_name = country.xpath(".//text()")[0]
        urls_contry.append({
            "country_name": filter_country_name,
            "country_url": country_url,
            "status": "pending"
        })

    print(f"Found {len(urls_contry)} countries")
    return urls_contry

def region_place_recursion(session, country_url, country_name=None, region_name=None):

    for country in country_url:
        countries_url = country["country_url"]

        with lock:
            if countries_url in visited_urls:
                continue
            visited_urls.add(countries_url)

        if not country_name:
            country_name = country.get("country_name")

        try:
            response = session.get(countries_url, headers=headers, cookies=cookies, timeout=10)
        except Exception as e:
            print("Request failed:", countries_url, e)
            continue

        save_gzip(response.text, countries_url, country_name, region_name)
        tree = html.fromstring(response.text)

        regions_batch = []
        places_batch = []

        regions_path_check = tree.xpath("//div[contains(@class,'regions')]")

        if regions_path_check:
            for r in regions_path_check:
                regions = r.xpath('.//a')
                for region in regions:
                    name = region.xpath('string(.)').strip()
                    relative_url = region.xpath('./@href')
                    relative_url = relative_url[0] if relative_url else ''
                    url = urljoin(countries_url, relative_url)
                    region_key = (country_name, url)

                    with lock:
                        if region_key in region_set:
                            continue
                        region_set.add(region_key)

                    region_data = {
                        "country_name": country_name,
                        "country_url": countries_url,
                        "region_name": name,
                        "region_url": url,
                        "status": "pending"
                    }

                    regions_batch.append(region_data)

                    region_place_recursion(
                        session,
                        [{"country_url": url}],
                        country_name=country_name,
                        region_name=name
                    )

        if regions_batch:
            insert_many("regions", regions_batch)

        zipcode_place_path = tree.xpath("//div[contains(@class,'place')]")
        if zipcode_place_path:
            for zip_block in zipcode_place_path:
                place_name = zip_block.xpath('string(.)').strip()
                parent = zip_block.getparent()
                zip_code = parent.xpath('.//div[contains(@class,"code")]/span/text()')
                zip_code = zip_code[0] if zip_code else ''
                place_key = (place_name, zip_code)

                with lock:
                    if place_key in place_set:
                        continue
                    place_set.add(place_key)

                place_data = {
                    "country_name": country_name,
                    "country_url": countries_url,
                    "region_name": region_name,
                    "region_url": countries_url,
                    "place": place_name,
                    "zip": zip_code,
                    "status": "done"
                }

                places_batch.append(place_data)

        if places_batch:
            insert_many("places", places_batch)

        if region_name:
            update_region_status(countries_url, "done")

# batch function
def create_batches(data, batch_size):
    for i in range(0, len(data), batch_size):
        yield data[i:i + batch_size]

# tread pool function
def process_country_batch(batch, table_name):
    session = requests.Session()

    for country in batch:
        region_place_recursion(session, [country])
        update_country_status(table_name, country["country_url"], "done")

# main funcion
def main_join(c_table_name):
    create_country_table(c_table_name)
    create_region_table()
    create_place_table()

    inserted_countries = data_extract_rec()

    insert_many(c_table_name, inserted_countries)

    countries_data = get_pending_countries(c_table_name)
    batches = list(create_batches(countries_data, 3))

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = []
        for batch in batches:
            futures.append(executor.submit(process_country_batch, batch, c_table_name))
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print("Thread error:", e)
    return "Done"

if __name__ == "__main__":
    country_table_name = "countries_information"
    main_join(country_table_name)