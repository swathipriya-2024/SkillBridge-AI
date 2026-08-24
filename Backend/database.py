import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Swathipriya@19",
        database="skillbridge_ai"
    )