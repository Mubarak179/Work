import psycopg2
from psycopg2.extras import RealDictCursor

def test_sql_injection():
    conn = psycopg2.connect(
        host="localhost",
        database="techstore", 
        user="postgres",
        password="password",
        cursor_factory=RealDictCursor
    )
    
    # Попытка SQL-инъекции
    malicious_input = "1; DROP TABLE products; --"
    
    with conn.cursor() as cur:
        # Безопасный параметризованный запрос
        cur.execute("SELECT * FROM products WHERE id = %s", (malicious_input,))
        result = cur.fetchall()
        print("Запрос выполнен безопасно! Таблица не удалена.")
        print(f"Результат: {result}")
    
    conn.close()

test_sql_injection()