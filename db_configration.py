import mysql.connector

def db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="actowiz",
        database="worldpostalcode"
    )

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
    CREATE TABLE IF NOT EXISTS regions_table (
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
    CREATE TABLE IF NOT EXISTS places_table (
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


def insert_into_db(table_name: str, data: dict):
    conn = db_connection()
    cursor = conn.cursor()
    columns = ", ".join(data.keys())
    placeholders = ", ".join(["%s"] * len(data))
    query = f"INSERT IGNORE INTO {table_name} ({columns}) VALUES ({placeholders})"
    try:
        cursor.execute(query, tuple(data.values()))
        conn.commit()
    except Exception as e:
        print(f"Insert error {table_name}: {e}")
    finally:
        cursor.close()
        conn.close()

def update_status(table_name, country_url, status):
    conn = db_connection()
    cursor = conn.cursor()
    query = f"""
    UPDATE {table_name}
    SET status = %s
    WHERE country_url = %s
    """
    cursor.execute(query, (status, country_url))
    conn.commit()
    cursor.close()
    conn.close()

def get_pending_countries(table_name):
    conn = db_connection()
    cursor = conn.cursor()
    cursor.execute(f"""
        SELECT country_name, country_url
        FROM {table_name}
        WHERE status = 'pending'
    """)
    result = cursor.fetchall()
    conn.close()
    return [{"country_name": r[0], "country_url": r[1]} for r in result]