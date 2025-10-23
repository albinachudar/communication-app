import psycopg2
from psycopg2 import sql
from PyQt5.QtWidgets import QMessageBox


def connect_db():
    try:
        conn = psycopg2.connect(
            dbname="companies",
            user="postgres",
            password="",
            host="localhost"
        )
        return conn
    except Exception as e:
        QMessageBox.critical(None, "Ошибка", f"Не удалось подключиться к БД:\n{e}")
        return None