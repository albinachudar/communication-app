from PyQt5 import QtWidgets, uic
from db import connect_db
from addContact_d import AddContactDialog


class AddNegotDialog(QtWidgets.QDialog):
    def __init__(self, organization_id=None, parent=None):
        super().__init__(parent)
        uic.loadUi("ui/addNegot.ui", self)
        self.setWindowTitle("Добавить переговоры")
        self.organization_id = organization_id

        self.pushButton.clicked.connect(self.add_contact_person)
        self.addNegot_2.clicked.connect(self.add_negotiation)

        self.load_employees()
        self.load_contacts()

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
                QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось получить имя организации:\n{str(e)}")
            finally:
                if conn:
                    conn.close()

    def load_employees(self):
        """Загружает список сотрудников в comboBox"""
        conn = None
        try:
            conn = connect_db()
            if not conn:
                return
            with conn.cursor() as cur:
                cur.execute("SELECT id, surname || ' ' || name AS full_name FROM employees ORDER BY surname")
                employees = cur.fetchall()
                for emp_id, full_name in employees:
                    self.comboBox.addItem(full_name, userData=emp_id)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить сотрудников:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def load_contacts(self):
        """Загружает контактные лица из contact_persons"""
        conn = None
        try:
            conn = connect_db()
            if not conn:
                return
            with conn.cursor() as cur:
                cur.execute("SELECT id, name_cp FROM contact_persons WHERE org_id = %s", (self.organization_id,))
                contacts = cur.fetchall()
                self.comboBox_2.clear()
                for contact_id, name in contacts:
                    self.comboBox_2.addItem(name, userData=contact_id)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить контакты:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def add_contact_person(self):
        """Открывает диалог добавления нового контактного лица"""
        dialog = AddContactDialog(organization_id=self.organization_id, parent=self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.load_contacts()

    def add_negotiation(self):
        topic = self.lineEdit.text().strip()
        negotiation_date = self.dateEdit.date().toString("yyyy-MM-dd")
        employee_id = self.comboBox.currentData()
        contact_person_id = self.comboBox_2.currentData()
        result = self.textEdit.toPlainText().strip()

        if not self.organization_id:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Организация не выбрана!")
            return

        if not topic or not employee_id or contact_person_id is None:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Тема, сотрудник и контактное лицо обязательны!")
            return

        conn = None
        try:
            conn = connect_db()
            with conn.cursor() as cur:
                cur.execute("SELECT name_cp, phone_cp FROM contact_persons WHERE id = %s", (contact_person_id,))
                contact_data = cur.fetchone()
                if not contact_data:
                    raise Exception("Контактное лицо не найдено")

                cp_name, cp_phone = contact_data

                cur.execute("""
                    INSERT INTO negotiations (
                        organization_id,
                        topic,
                        negotiation_date,
                        cp_name,
                        cp_phone,
                        employee_id,
                        result
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    self.organization_id,
                    topic,
                    negotiation_date,
                    cp_name,
                    cp_phone,
                    employee_id,
                    result
                ))
                conn.commit()
                QtWidgets.QMessageBox.information(self, "Успех", "Переговоры успешно добавлены!")
                self.accept()
        except Exception as e:
            conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось добавить переговоры:\n{str(e)}")
        finally:
            if conn:
                conn.close()