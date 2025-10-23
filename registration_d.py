from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QDialog, QMessageBox, QLineEdit
from PyQt5.uic import loadUi
import hashlib
import db


class RegistrationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        loadUi("ui/registration.ui", self)

        self.pushButton.clicked.connect(self.register_user)
        
    def register_user(self):
        login = self.lineEdit.text().strip()
        password = self.lineEdit_2.text().strip()
        surname = self.lineEdit_3.text().strip()
        name = self.lineEdit_4.text().strip()
        patronymic = self.lineEdit_5.text().strip()
        position = self.lineEdit_6.text().strip()

        if not all([login, password, surname, name, position]):
            QMessageBox.warning(self, "Ошибка", "Все обязательные поля должны быть заполнены.")
            return

        conn = None
        cursor = None
        try:
            conn = db.connect_db()
            if not conn:
                return

            cursor = conn.cursor()

            cursor.execute("SELECT id FROM users WHERE login = %s", (login,))
            if cursor.fetchone():
                QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином уже существует.")
                return

            password_hash = hashlib.sha256(password.encode()).hexdigest()

            cursor.execute("""
                INSERT INTO users (login, password_hash)
                VALUES (%s, %s)
                RETURNING id
            """, (login, password_hash))
            
            user_id = cursor.fetchone()[0]

            cursor.execute("""
                INSERT INTO employees (user_id, surname, name, patronymic, position)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, surname, name, patronymic, position))

            conn.commit()

            QMessageBox.information(self, "Успех", "Вы успешно зарегистрированы!")
            self.accept()
            self.open_auth()

        except Exception as e:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Не удалось зарегистрировать пользователя:\n{str(e)}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def open_auth(self):
        from auth_d import AuthDialog
        dialog = AuthDialog(self.parent())
        dialog.exec_()