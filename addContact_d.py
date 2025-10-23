# addContact_d.py
from PyQt5 import QtWidgets, uic
from db import connect_db

class AddContactDialog(QtWidgets.QDialog):
    def __init__(self, organization_id=None, parent=None):
        super().__init__(parent)
        uic.loadUi("ui/addContact.ui", self)
        self.setWindowTitle("Добавить контактное лицо")
        self.organization_id = organization_id
        self.pushButton.clicked.connect(self.add_contact)

        if organization_id:
            conn = None
            try:
                conn = connect_db()
                with conn.cursor() as cur:
                    cur.execute("SELECT short_name FROM requisites WHERE organization_id = %s", (organization_id,))
                    result = cur.fetchone()
                    if result:
                        self.label_3.setText(result[0])
            except Exception as e:
                QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные организации:\n{str(e)}")
            finally:
                if conn:
                    conn.close()

    def add_contact(self):
        name = self.lineEdit.text().strip()
        phone = self.lineEdit_2.text().strip()
        position = self.lineEdit_3.text().strip()

        if not name or not phone:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Имя и телефон обязательны!")
            return

        conn = None
        try:
            conn = connect_db()
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO contact_persons (org_id, name_cp, phone_cp, position_cp)
                    VALUES (%s, %s, %s, %s)
                """, (self.organization_id, name, phone, position))
                conn.commit()
                QtWidgets.QMessageBox.information(self, "Успех", "Контакт успешно добавлен.")
                self.accept()
        except Exception as e:
            conn.rollback()
            print(f"Не удалось добавить контакт:\n{str(e)}")
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось добавить контакт:\n{str(e)}")
        finally:
            if conn:
                conn.close()
    
    def get_contact_data(self):
        return self.nameLineEdit.text().strip(), self.phoneLineEdit.text().strip()