from PyQt5 import QtWidgets, uic, QtCore
from db import connect_db
from addContact_d import AddContactDialog
from contactSelector_d import ContactSelectorDialog


class NegotInfoDialog(QtWidgets.QDialog):
    def __init__(self, negotiation_id, parent=None):
        super().__init__(parent)
        self.negotiation_id = negotiation_id
        self.org_id = None
        self.contacts = []
        self.employees = []

        uic.loadUi("ui/negotInfo.ui", self)
        self.init_ui()

    def init_ui(self):
        self.load_data()
        self.load_employees()

        self.pushButton.clicked.connect(self.save_changes)
        self.pushButton_2.clicked.connect(self.delete_negotiation)
        self.pushButton_3.clicked.connect(self.add_contact_person)
        self.pushButton_4.clicked.connect(self.change_contact_person)

    def load_data(self):
        conn = connect_db()
        if not conn:
            return
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        n.negotiation_date,
                        r.organization_id,
                        r.short_name,
                        n.topic,
                        n.cp_name,
                        n.cp_phone,
                        e.id AS employee_id,
                        e.surname || ' ' || e.name AS employee_name,
                        n.result
                    FROM negotiations n
                    LEFT JOIN requisites r ON n.organization_id = r.organization_id
                    LEFT JOIN employees e ON n.employee_id = e.id
                    WHERE n.id = %s;
                """, (self.negotiation_id,))
                result = cur.fetchone()
                if result:
                    date, org_id, short_name, topic, cp_name, cp_phone, emp_id, emp_name, result_text = result
                    self.label.setText(f"Переговоры от {date}")
                    self.label_7.setText(short_name)
                    self.lineEdit.setText(topic)
                    self.textEdit.setPlainText(result_text)
                    self.org_id = org_id

                    index = self.comboBox.findText(emp_name)
                    if index >= 0:
                        self.comboBox.setCurrentIndex(index)

                    self.label_8.setText(cp_name or "Не указано")
                    self.label_9.setText(cp_phone or "—")

        finally:
            if conn:
                conn.close()

    def load_employees(self):
        """Загружает список сотрудников"""
        conn = connect_db()
        if not conn:
            return
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, surname || ' ' || name FROM employees;")
                employees = cur.fetchall()
                self.employees = employees
                self.comboBox.clear()
                for emp_id, name in employees:
                    self.comboBox.addItem(name, userData=emp_id)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить сотрудников:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def save_changes(self):
        topic = self.lineEdit.text().strip()
        cp_name = self.label_8.text()
        cp_phone = self.label_9.text()
        employee_id = self.comboBox.currentData()
        result = self.textEdit.toPlainText().strip()

        conn = connect_db()
        if not conn:
            QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к БД")
            return

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE negotiations SET
                        topic = %s,
                        cp_name = %s,
                        cp_phone = %s,
                        employee_id = %s,
                        result = %s
                    WHERE id = %s;
                """, (topic, cp_name, cp_phone, employee_id, result, self.negotiation_id))
                conn.commit()
                QtWidgets.QMessageBox.information(self, "Успех", "Изменения сохранены.")
                self.accept()
        except Exception as e:
            conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изменения:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def delete_negotiation(self):
        reply = QtWidgets.QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите удалить эти переговоры?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        if reply == QtWidgets.QMessageBox.Yes:
            conn = connect_db()
            if not conn:
                return
            try:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM negotiations WHERE id = %s;", (self.negotiation_id,))
                    conn.commit()
                    QtWidgets.QMessageBox.information(self, "Успех", "Переговоры удалены.")
                    self.reject()
            except Exception as e:
                conn.rollback()
                QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось удалить переговоры:\n{str(e)}")
            finally:
                if conn:
                    conn.close()

    def add_contact_person(self):
        """Открывает диалог добавления нового контактного лица"""
        if not self.org_id:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Организация не определена.")
            return

        dialog = AddContactDialog(organization_id=self.org_id, parent=self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.load_contacts()
            
    def change_contact_person(self):
        if not self.org_id:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Организация не определена.")
            return

        dialog = ContactSelectorDialog(org_id=self.org_id, parent=self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            contact = dialog.get_selected_contact()
            if contact:
                name, phone = contact
                self.label_8.setText(name)
                self.label_9.setText(phone)