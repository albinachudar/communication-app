# add_event_dialog.py
from PyQt5 import QtWidgets, uic
from db import connect_db


class AddEventDialog(QtWidgets.QDialog):
    def __init__(self, organization_id, conn=None):
        super().__init__()
        uic.loadUi("ui/addEvent.ui", self)
        self.organization_id = organization_id
        self.conn = conn or connect_db()

        self.pushButton.clicked.connect(self.add_event)

        self.load_data()

    def load_data(self):
        if not self.conn:
            QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            return

        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT full_name FROM organization_info WHERE organization_id = %s", (self.organization_id,))
                org_result = cur.fetchone()
                if org_result:
                    self.label_3.setText(org_result[0])

                cur.execute("""
                                SELECT id, surname || ' ' || name AS full_name
                                FROM employees
                                ORDER BY surname, name
                            """, (self.organization_id,))
                rows = cur.fetchall()
                for emp_id, name in rows:
                    self.comboBox.addItem(name, userData=emp_id)

        except Exception as e:
            print(f"Ошибка загрузки данных: {str(e)}")
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки данных: {str(e)}")

    def add_event(self):
        event_date = self.dateEdit.date().toPyDate()
        event_name = self.lineEdit.text().strip()
        responsible_id = self.comboBox.currentData()
        event_info = self.textEdit.toPlainText()
        recurrence = self.comboBox_2.currentText()

        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                            INSERT INTO important_dates (
                                organization_id,
                                event_date,
                                event_name,
                                responsible_staff_id,
                                event_info,
                                recurrence
                            ) VALUES (%s, %s, %s, %s, %s, %s)
                            RETURNING id
                        """, (
                self.organization_id,
                event_date,
                event_name,
                responsible_id,
                event_info,
                recurrence
            ))
                self.conn.commit()
                self.accept()
        except Exception as e:
            self.conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось добавить событие: {str(e)}")