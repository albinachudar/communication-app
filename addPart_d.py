from PyQt5 import QtWidgets, uic
from db import connect_db
from addContact_d import AddContactDialog


class AddPartnerDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        uic.loadUi("ui/addPart.ui", self)
        self.setWindowTitle("Добавление нового партнера")

        self.contacts = []

        # Привязываем сигналы
        self.pushButton.clicked.connect(self.add_partner)
        self.pushButton_2.clicked.connect(self.open_add_contact_dialog)
        self.pushButton_3.clicked.connect(self.remove_contact)

    def open_add_contact_dialog(self):
        name, ok = QtWidgets.QInputDialog.getText(self, "Контактное лицо", "Введите имя:")
        if not ok or not name.strip():
            return

        phone, ok = QtWidgets.QInputDialog.getText(self, "Контактное лицо", "Введите телефон:")
        if not ok or not phone.strip():
            return

        position, ok = QtWidgets.QInputDialog.getText(self, "Контактное лицо", "Введите должность:")
        if not ok:
            position = ""

        self.add_contact_to_table(name.strip(), phone.strip(), position.strip())

    def add_contact_to_table(self, name, phone, position):
        row = self.tableWidget.rowCount()
        self.tableWidget.insertRow(row)
        self.tableWidget.setItem(row, 0, QtWidgets.QTableWidgetItem(name))
        self.tableWidget.setItem(row, 1, QtWidgets.QTableWidgetItem(phone))
        self.tableWidget.setItem(row, 2, QtWidgets.QTableWidgetItem(position))

        self.contacts.append((name, phone, position))

    def remove_contact(self):
        selected_items = self.tableWidget.selectedItems()
        if not selected_items:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите контакт для удаления")
            return

        row = selected_items[0].row()
        self.tableWidget.removeRow(row)
        del self.contacts[row]

    def add_partner(self):
        try:
            conn = connect_db()
            if not conn:
                QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к БД")
                return

            with conn.cursor() as cur:
                full_name = self.lineEdit_7.text().strip()
                short_name = self.lineEdit_11.text().strip()
                communication_area = self.deyatLE.text().strip()
                copf = self.lineEdit_8.text().strip()
                data_reg = self.dateEdit.date().toString("yyyy-MM-dd")
                lic = self.lineEdit_9.text().strip()
                director_name = self.lineEdit_5.text().strip()
                director_position = self.lineEdit_6.text().strip()
                email = self.lineEdit_3.text().strip()
                postal_address = self.lineEdit_4.text().strip()
                ogrn = self.lineEdit_10.text().strip()
                additional_info = self.textEdit.toPlainText().strip()

                org_id_text = self.orgIDLE.text().strip()
                if not org_id_text.isdigit():
                    QtWidgets.QMessageBox.warning(self, "Ошибка", "Код организации должен быть числом")
                    return

                org_id = int(org_id_text)

                cur.execute("SELECT 1 FROM organization_info WHERE organization_id = %s", (org_id,))
                if cur.fetchone():
                    raise Exception("Организация с таким кодом уже существует")

                cur.execute("""
                    INSERT INTO organization_info 
                    (organization_id, full_name, copf, communication_area, data_reg, lic)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (org_id, full_name, copf, communication_area, data_reg, lic))

                cur.execute("""
                    INSERT INTO requisites (
                        organization_id,
                        short_name,
                        postal_address,
                        email,
                        ogrn,
                        director_name,
                        director_position,
                        additional_info
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    org_id,
                    short_name,
                    postal_address,
                    email,
                    ogrn,
                    director_name,
                    director_position,
                    additional_info
                ))

                # Вставляем контактные лица
                for name, phone, position in self.contacts:
                    cur.execute("""
                        INSERT INTO contact_persons (org_id, name_cp, phone_cp, position_cp)
                        VALUES (%s, %s, %s, %s)
                    """, (org_id, name, phone, position))

                conn.commit()
                QtWidgets.QMessageBox.information(self, "Успех", "Партнер и контакты успешно добавлены!")
                self.accept()

        except Exception as e:
            conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось добавить партнера:\n{str(e)}")
        finally:
            if conn:
                conn.close()