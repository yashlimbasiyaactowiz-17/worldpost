from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from lxml import etree, html
import requests
from db_configration import *
from urllib.parse import urljoin
from gzip_handler import save_gzip # file 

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

lock = Lock() # lock is used to prevent the race condition

def data_extract_rec()->None:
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

def region_place_recursion(country_url:str, session, executor, country_name=None, region_name=None):
    for country in country_url:
        countries_url = country["country_url"] # extract url from country url
        with lock:
            if countries_url in visited_urls: # if country url is exist
                continue
            visited_urls.add(countries_url) # athervise append in the list
        
        if not country_name:
            country_name = country.get("country_name")

        # response = requests.get(countries_url) # request on contries_url
        response = session.get(countries_url, timeout=10) # timeout is used to set the time limit for the request
        save_gzip(response.text, countries_url, country_name, region_name) # save_gzip is funcction to strore in gzip form from gzip handler
        tree = html.fromstring(response.text)

        # regions path to find region
        regions_path_check = tree.xpath("//div[contains(@class,'regions')]")

        # check that cndition and find its region
        if regions_path_check:
            for r in regions_path_check:
                regions = r.xpath('.//a')  # extract elments from a tag
                for region in regions:
                    name = region.xpath('string(.)').strip() # extract region name
                    relative_url = region.xpath('./@href') # extract region url
                    relative_url = relative_url[0] if relative_url else ''
                    url = urljoin(countries_url, relative_url)
                    region_key = (country_name, url)

                    with lock:
                        if region_key not in region_set: # region_Set is used to store the region url and country name
                            region_set.add(region_key) # add region url and country name in the region_set
                    
                            region_data = { # structure of region data
                                "country_name": country_name,
                                "country_url": countries_url,
                                "region_name": name,
                                "region_url": url,
                                "status": "pending"
                            }
                            # print("REGION:", region_data)
                            insert_many("regions_info", [region_data]) # insert data into region table
                    # than recursion on region url
                    executor.submit(region_place_recursion, [{"country_url": url}], session, executor, country_name, name)

        # check the page contains zipcode
        zipcode_place_path = tree.xpath("//div[contains(@class,'place')]") # path for zipcode
        if zipcode_place_path: # if zip code find
            for zip_block in zipcode_place_path:
                place_name = zip_block.xpath('string(.)').strip() # extract place name
                parent = zip_block.getparent()
                zip_code = parent.xpath('.//div[contains(@class,"code")]/span/text()')  #path to find zip code
                zip_code = zip_code[0] if zip_code else '' # if zip code not found then empty string
                place_key = (place_name, zip_code)
                with lock:
                    if place_key not in place_set: # place_set is used to store the place url and country name
                        place_set.add(place_key) # add place url and country name in the place_set
                        # structure of place data
                        place_data = {
                            "country_name": country_name,
                            "country_url": countries_url,
                            "region_name": region_name,
                            "region_url": countries_url,
                            "place": place_name,
                            "zip": zip_code,
                            "status": "done"
                        }
                        # print("PLACE:", place_data)
                        insert_many("places_info", [place_data]) # insert into insert table 


# batch function
def create_batches(data:list, batch_size:int):
    for i in range(0, len(data), batch_size):
        yield data[i:i + batch_size]

# tread pool function
def process_country_batch(batch:list, table_name:str,executor):
    session = requests.Session() # reuse same session (fast request)    
    for country in batch:
        region_place_recursion([country], session, executor)
        update_status(table_name, country["country_url"], "done")

# main funcion
def main_join(c_table_name:str)->None:

    #  Database part 
    create_country_table(c_table_name) # function to create country table
    create_region_table() # region function table create
    create_place_table() # palece function table create

    # Country extract
    inserted_countries = data_extract_rec() # country name and url find and make

    for country in inserted_countries:  # insert the country data into country table
        insert_many(c_table_name,[country])

    # batch size 3 and 10 workers
    countries_data = get_pending_countries(c_table_name) # db_configration function get_pending_countries
    batches = list(create_batches(countries_data, 20))


    # USE thre is 10 workers
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = []
        for batch in batches:
            futures.append(executor.submit(process_country_batch, batch, c_table_name, executor))
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print("Thread error:", e)
    return "Done"

if __name__ == "__main__":
    country_table_name = "countries_information" # table that given
    main_join(country_table_name)