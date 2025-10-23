from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QDialog, QMessageBox, QLineEdit
from PyQt5.uic import loadUi
from registration_d import RegistrationDialog
import hashlib
import db


class AuthDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        loadUi("ui/auth.ui", self)

        self.setModal(True)
        self.login_input = self.lineEdit
        self.password_input = self.lineEdit_2
        
        self.password_input.setEchoMode(QLineEdit.Password)

        self.authBtn.clicked.connect(self.handle_login)
        self.registrationBtn.clicked.connect(self.open_registration)

    def handle_login(self):
        login = self.login_input.text().strip()
        password = self.password_input.text().strip()

        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Введите логин и пароль")
            return

        user_data = self.check_login(login, password)

        if user_data:
            self.user_data = user_data
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")

    def check_login(self, login, password):
        """Проверяет логин и пароль в БД. Возвращает словарь с данными пользователя или None"""
        conn = db.connect_db()
        if not conn:
            return None

        cursor = conn.cursor()
        password_hash = hashlib.sha256(password.encode()).hexdigest()

        try:
            cursor.execute("""
                SELECT u.id, u.login, e.surname, e.name, e.patronymic, e.position
                FROM users u
                LEFT JOIN employees e ON e.user_id = u.id
                WHERE u.login = %s AND u.password_hash = %s
            """, (login, password_hash))

            result = cursor.fetchone()

            if result:
                return {
                    'id': result[0],
                    'login': result[1],
                    'surname': result[2],
                    'name': result[3],
                    'patronymic': result[4],
                    'position': result[5]
                }
            return None
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при входе: {e}")
            return None
        finally:
            conn.close()

    def get_user_data(self):
        return getattr(self, 'user_data', None)

    def open_registration(self):
        reg_dialog = RegistrationDialog(self.parent())
        reg_dialog.exec_()