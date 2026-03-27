import os
from mysql.connector import pooling

connection_pool = pooling.MySQLConnectionPool(
    pool_name="mypool",
    pool_size=10,          
    pool_reset_session=True,
    host=os.getenv("DB_HOST", "localhost"),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", "actowiz"),
    database=os.getenv("DB_NAME", "worldpostalcode")
)


def db_connection():
    return connection_pool.get_connection()


def create_country_table(table_name: str):
    conn = db_connection()
    cursor = conn.cursor()
    query = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id INT AUTO_INCREMENT PRIMARY KEY,
        country_name VARCHAR(255) NOT NULL,
        country_url VARCHAR(255) NOT NULL,
        status VARCHAR(50) NOT NULL,
        UNIQUE KEY unique_country (country_url)
    );
    """
    cursor.execute(query)
    conn.commit()
    cursor.close()
    conn.close()


def create_region_table():
    conn = db_connection()
    cursor = conn.cursor()
    query = """
    CREATE TABLE IF NOT EXISTS regions(
        id INT AUTO_INCREMENT PRIMARY KEY,
        country_name VARCHAR(255),
        country_url VARCHAR(255),
        region_name VARCHAR(255),
        region_url VARCHAR(255),
        status VARCHAR(50),
        UNIQUE KEY unique_region (country_url, region_url)
    );
    """
    cursor.execute(query)
    conn.commit()
    cursor.close()
    conn.close()


def create_place_table():
    conn = db_connection()
    cursor = conn.cursor()
    query = """
    CREATE TABLE IF NOT EXISTS places(
        id INT AUTO_INCREMENT PRIMARY KEY,
        country_name VARCHAR(255),
        country_url VARCHAR(255),
        region_name VARCHAR(255),
        region_url VARCHAR(255),
        place VARCHAR(255),
        zip VARCHAR(50),
        status VARCHAR(50),
        UNIQUE KEY unique_place (region_url, place, zip)
    );
    """
    cursor.execute(query)
    conn.commit()
    cursor.close()
    conn.close()


def insert_many(table_name: str, data_list: list):
    if not data_list:
        return

    retries = 3

    for attempt in range(retries):
        conn = db_connection()
        cursor = conn.cursor()

        columns = ", ".join(data_list[0].keys())
        placeholders = ", ".join(["%s"] * len(data_list[0]))
        query = f"INSERT IGNORE INTO {table_name} ({columns}) VALUES ({placeholders})"
        values = [tuple(d.values()) for d in data_list]

        try:
            cursor.executemany(query, values)
            conn.commit()
            cursor.close()
            conn.close()
            return

        except Exception as e:
            conn.rollback()
            cursor.close()
            conn.close()

            if "1213" in str(e):
                import time
                time.sleep(0.5 * (attempt + 1))
                continue
            else:
                print(f"Insert many error [{table_name}]: {e}")
                return

    print(f"Insert failed after retries [{table_name}]")
def update_country_status(table_name: str, country_url: str, status: str):
    return update_status(table_name, country_url, status)

def update_status(table_name: str, country_url: str, status: str):
    conn = db_connection()
    cursor = conn.cursor()
    query = f"""
    UPDATE {table_name}
    SET status = %s
    WHERE country_url = %s
    """
    try:
        cursor.execute(query, (status, country_url))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Update status error [{table_name}]: {e}")
    finally:
        cursor.close()
        conn.close()

# New function added to handle dynamic region status
def update_region_status(region_url: str, status: str):
    conn = db_connection()
    cursor = conn.cursor()
    query = "UPDATE regions SET status = %s WHERE region_url = %s"
    try:
        cursor.execute(query, (status, region_url))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Update region status error: {e}")
    finally:
        cursor.close()
        conn.close()


def get_pending_countries(table_name: str):
    conn = db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(f"""
            SELECT country_name, country_url
            FROM {table_name}
            WHERE status = 'pending'
        """)
        result = cursor.fetchall()
        return [{"country_name": r[0], "country_url": r[1]} for r in result]
    except Exception as e:
        print(f"Fetch error [{table_name}]: {e}")
        return []
    finally:
        cursor.close()
        conn.close()