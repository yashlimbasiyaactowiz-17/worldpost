from lxml import etree,html
import requests
from db_configration import *
from urllib.parse import urljoin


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

def data_extract_rec():
    session = requests.Session()
    based_url = "https://worldpostalcode.com"
    response = session.get(based_url + "/", headers=headers, cookies=cookies)
    tree = html.fromstring(response.text)
    urls_contry = []

    for country in tree.xpath('//div[contains(@class,"regions")]//a'):

        country_url_data = country.xpath('string(./@href)')
        country_url = based_url + country_url_data
        filter_country_name = country.xpath(".//text()")[0]  # This the filter name that are use in url_country dict
        urls_contry.append({"country_name":filter_country_name,"country_url": country_url,"status":"pending"})



    print(f"Found {len(urls_contry)} countries")
    # print(urls_contry)
    return urls_contry

def region_place_recursion(country_url):
    for country in country_url[0:5]:

        countries_url = country["country_url"]
        response = requests.get(countries_url)
        tree = html.fromstring(response.text)

        regions_path_check = tree.xpath("//div[contains(@class,'regions')]")

        if regions_path_check:
            for r in regions_path_check:
                regions = r.xpath('.//a')

                for region in regions:
                    name = region.xpath('string(.)').strip()
                    relative_url = region.xpath('./@href')
                    relative_url = relative_url[0] if relative_url else ''

                    url = urljoin(countries_url, relative_url)

                    print("REGION:", name, url)

                    region_place_recursion([{"country_url": url}])


        zipcode_place_path = tree.xpath("//div[contains(@class,'place')]")

        if zipcode_place_path:
            for zip_block in zipcode_place_path:
                place_name = zip_block.xpath('string(.)').strip()

                # go to parent to get code
                parent = zip_block.getparent()

                zip_code = parent.xpath('.//div[contains(@class,"code")]/span/text()')
                zip_code = zip_code[0] if zip_code else ''


                print("PLACE:", place_name, "| ZIP:", zip_code)

def main_join(c_table_name):
    # create tabele country
    create_country_table(c_table_name)
    # extracted data
    countries_data = data_extract_rec()
    # insert data in table

    region_place_recursion(countries_data)

    for country in countries_data:
        insert_into_db(c_table_name, country)
    return "Data inserted! In Countryes table"

if __name__ == "__main__":

    country_table_name = "countries_information"
    main_join(country_table_name)