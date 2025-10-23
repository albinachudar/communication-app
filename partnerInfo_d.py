from PyQt5 import QtWidgets, QtCore, uic
from PyQt5.QtCore import QDate
from db import connect_db
from addContact_d import AddContactDialog
from importantDates_d import ImportantDatesDialog


class PartnerInfoDialog(QtWidgets.QDialog):
    def __init__(self, organization_id, parent=None):
        super().__init__(parent)
        self.organization_id = organization_id

        uic.loadUi("ui/partInfo.ui", self)
        self.setWindowTitle("Информация о партнере")
        self.setModal(True)

        self.pushButton.clicked.connect(self.save_changes)
        self.pushButton_2.clicked.connect(self.delete_partner)
        self.pushButton_3.clicked.connect(self.add_contact)
        self.pushButton_4.clicked.connect(self.remove_contact)
        self.pushButton_5.clicked.connect(self.open_important_dates)

        self.load_partner_data()
        self.load_contacts()

    def open_important_dates(self):
        conn = connect_db()
        if not conn:
            QtWidgets.QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к базе данных")
            return

        dialog = ImportantDatesDialog(self.organization_id, conn)
        dialog.exec_()
        
    def load_partner_data(self):
        conn = None
        try:
            conn = connect_db()
            if not conn:
                raise Exception("Нет подключения к БД")

            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        oi.full_name,
                        oi.communication_area,
                        oi.data_reg,
                        oi.copf,
                        oi.lic,
                        r.short_name,
                        r.email,
                        r.postal_address,
                        r.ogrn,
                        r.director_name,
                        r.director_position,
                        r.additional_info
                    FROM organization_info oi
                    LEFT JOIN requisites r ON r.organization_id = oi.organization_id
                    WHERE oi.organization_id = %s
                """, (self.organization_id,))
                result = cur.fetchone()

                if not result:
                    raise Exception("Организация не найдена")

                full_name, area, data_reg, copf, lic, short_name, email, address, ogrn, director_name, director_pos, add_info = result

                self.shortNameLabel.setText(short_name or "")
                self.deyatLE.setText(area or "")
                
                if data_reg:
                    self.dateEdit.setDate(QDate.fromString(str(data_reg), "yyyy-MM-dd"))
                else:
                    self.dateEdit.setDate(QDate.currentDate())

                self.orgIDLE.setText(str(self.organization_id))
                self.lineEdit_3.setText(email or "")
                self.lineEdit_4.setText(address or "")
                self.lineEdit_7.setText(full_name or "")
                self.lineEdit_10.setText(ogrn or "")
                self.lineEdit_5.setText(director_name or "")
                self.lineEdit_6.setText(director_pos or "")
                self.lineEdit_8.setText(copf or "")
                self.lineEdit_9.setText(lic or "Действующая")
                self.textEdit.setText(add_info or "")

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def load_contacts(self):
        self.tableWidget.setRowCount(0)
        conn = None
        try:
            conn = connect_db()
            if not conn:
                return
            with conn.cursor() as cur:
                cur.execute("SELECT id, name_cp, phone_cp, position_cp FROM contact_persons WHERE org_id = %s", (self.organization_id,))
                contacts = cur.fetchall()

                for row, (contact_id, name, phone, position) in enumerate(contacts):
                    self.tableWidget.insertRow(row)
                    self.tableWidget.setItem(row, 0, QtWidgets.QTableWidgetItem(name or ""))
                    self.tableWidget.setItem(row, 1, QtWidgets.QTableWidgetItem(phone or ""))
                    self.tableWidget.setItem(row, 2, QtWidgets.QTableWidgetItem(position or ""))

                    item = QtWidgets.QTableWidgetItem()
                    item.setData(QtCore.Qt.UserRole, contact_id)
                    self.tableWidget.setItem(row, 3, item)

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить контакты:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def add_contact(self):
        """Открывает диалог добавления нового контактного лица"""
        dialog = AddContactDialog(organization_id=self.organization_id, parent=self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.load_contacts()

    def remove_contact(self):

        selected_items = self.tableWidget.selectedItems()
        if not selected_items:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите контакт для удаления")
            return

        row = selected_items[0].row()
        print("Количество колонок:", self.tableWidget.columnCount())
        print("Количество строк:", self.tableWidget.rowCount())
        print("Выбранная строка:", row)
        contact_item = self.tableWidget.item(row, 2)
        print(contact_item)
        if not contact_item:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Контакт не найден")
            return

        contact_id = contact_item.data(QtCore.Qt.UserRole)

        reply = QtWidgets.QMessageBox.question(
            self,
            "Подтверждение",
            "Вы уверены, что хотите удалить это контактное лицо?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )

        if reply == QtWidgets.QMessageBox.Yes:
            conn = None
            try:
                conn = connect_db()
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM contact_persons WHERE id = %s", (contact_id,))
                    conn.commit()
                    self.load_contacts()
                    QtWidgets.QMessageBox.information(self, "Успех", "Контакт удален.")
            except Exception as e:
                conn.rollback()
                QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось удалить контакт:\n{str(e)}")
            finally:
                if conn:
                    conn.close()

    def save_changes(self):
        try:
            conn = connect_db()
            if not conn:
                raise Exception("Нет подключения к БД")

            data_reg = self.dateEdit.date().toString("yyyy-MM-dd")

            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE organization_info SET
                        full_name = %s,
                        communication_area = %s,
                        data_reg = %s,
                        copf = %s,
                        lic = %s
                    WHERE organization_id = %s
                """, (
                    self.lineEdit_7.text().strip(),
                    self.deyatLE.text().strip(),
                    data_reg,
                    self.lineEdit_8.text().strip(),
                    self.lineEdit_9.text().strip(),
                    self.organization_id
                ))

                cur.execute("""
                    UPDATE requisites SET
                        short_name = %s,
                        email = %s,
                        postal_address = %s,
                        ogrn = %s,
                        additional_info = %s,
                        director_name = %s,
                        director_position = %s
                    WHERE organization_id = %s
                """, (
                    self.shortNameLabel.text().strip(),
                    self.lineEdit_3.text().strip(),
                    self.lineEdit_4.text().strip(),
                    self.lineEdit_10.text().strip(),
                    self.textEdit.toPlainText().strip(),
                    self.lineEdit_5.text().strip(),
                    self.lineEdit_6.text().strip(),
                    self.organization_id
                ))

                conn.commit()
                QtWidgets.QMessageBox.information(self, "Успех", "Изменения успешно сохранены.")
                self.accept()

        except Exception as e:
            conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изменения:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def delete_partner(self):
        """Удаление организации"""
        reply = QtWidgets.QMessageBox.question(
            self,
            "Подтверждение удаления",
            "Вы уверены, что хотите удалить эту организацию? Это действие необратимо.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        if reply == QtWidgets.QMessageBox.Yes:
            conn = None
            try:
                conn = connect_db()
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM requisites WHERE organization_id = %s", (self.organization_id,))
                    cur.execute("DELETE FROM organization_info WHERE organization_id = %s", (self.organization_id,))
                    conn.commit()
                self.done(999)
            except Exception as e:
                conn.rollback()
                QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось удалить организацию:\n{str(e)}")
            finally:
                if conn:
                    conn.close()