import mysql.connector


def db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="actowiz",
        database="worldpostalcode"
    )


# create country tabels
def create_country_table(table_name: str):
    conn = db_connection()
    cursor = conn.cursor()

    query = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id INT AUTO_INCREMENT PRIMARY KEY,
        country_name VARCHAR(255) NOT NULL,
        country_url VARCHAR(255) NOT NULL,
        status VARCHAR(255) NOT NULL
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
        print(f"Error inserting into {table_name}: {e}")
    finally:
        cursor.close()
        conn.close()

def get_pending_urls(table_name):
    conn = db_connection()
    cursor = conn.cursor()
    cursor.execute(f"""
        SELECT page_number, page_url 
        FROM {table_name}
        WHERE status = 'pending'
        ORDER BY page_number
    """)
    result = cursor.fetchall()
    conn.close()
    return result

def update_status_done(table_name, page_number):
    conn = db_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"UPDATE {table_name} SET status = 'done' WHERE page_number = %s",
        (page_number,)
    )
    conn.commit()
    conn.close()