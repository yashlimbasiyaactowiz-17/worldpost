# from concurrent.futures import ThreadPoolExecutor, as_completed
#
# def process_country_batch(batch, table_name):
#     for country in batch:
#         region_place_recursion([country])
#         update_status(table_name, country["country_url"], "done")
#
# def create_batches(data, batch_size):
#     for i in range(0, len(data), batch_size):
#         yield data[i:i + batch_size]