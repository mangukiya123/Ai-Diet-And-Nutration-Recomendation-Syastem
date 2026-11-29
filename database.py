import psycopg2

def get_connection():
    conn = psycopg2.connect(
        host="localhost",
        database="ai_diet_system",
        user="postgres",
        password="tanisha",
        port="5432"
    )
    return conn