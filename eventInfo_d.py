from PyQt5 import QtWidgets, uic
from PyQt5.QtWidgets import QDialog, QMessageBox


class EventInfoDialog(QDialog):
    def __init__(self, event_id, conn):
        super().__init__()
        uic.loadUi("ui/eventInfo.ui", self)

        self.conn = conn
        self.event_id = event_id

        self.pushButton_2.clicked.connect(self.save_event)
        self.pushButton_3.clicked.connect(self.delete_event)
        self.pushButton.clicked.connect(self.show_organization_info)

        self.load_event_data()

    def load_event_data(self):
        if not self.conn:
            QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            return

        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                                SELECT d.event_date, d.event_name, d.responsible_staff_id, d.event_info, 
                                    d.organization_id, d.recurrence
                                FROM important_dates d
                                WHERE d.id = %s
                            """, (self.event_id,))
                row = cur.fetchone()

                if not row:
                    QMessageBox.warning(self, "Ошибка", "Событие не найдено")
                    self.reject()
                    return

                event_date, event_name, staff_id, info, organization_id, recurrence = row

                self.comboBox_2.setCurrentText(recurrence)

                self.dateEdit.setDate(event_date)
                self.lineEdit.setText(event_name)
                self.textEdit.setPlainText(info or "")

                self.organization_id = organization_id

                cur.execute("""
                    SELECT full_name 
                    FROM organization_info 
                    WHERE organization_id = %s
                """, (organization_id,))
                org_result = cur.fetchone()
                if org_result:
                    self.label_3.setText(org_result[0])

                cur.execute("""
                    SELECT e.id, e.surname || ' ' || e.name AS full_name
                    FROM employees e
                    JOIN negotiations n ON e.id = n.employee_id
                    WHERE n.organization_id = %s
                    GROUP BY e.id, e.surname, e.name
                    ORDER BY e.surname, e.name
                """, (organization_id,))
                rows = cur.fetchall()

                self.comboBox.clear()
                for emp_id, name in rows:
                    self.comboBox.addItem(name, userData=emp_id)
                    if emp_id == staff_id:
                        self.comboBox.setCurrentIndex(self.comboBox.count() - 1)

        except Exception as e:
            print(f"Ошибка загрузки данных: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки данных: {str(e)}")

    def save_event(self):
        event_date = self.dateEdit.date().toPyDate()
        event_name = self.lineEdit.text().strip()
        responsible_id = self.comboBox.currentData()
        event_info = self.textEdit.toPlainText()

        if not event_name:
            QMessageBox.warning(self, "Ошибка", "Введите название события")
            return

        try:
            with self.conn.cursor() as cur:
                recurrence = self.comboBox_2.currentText()

                cur.execute("""
                    UPDATE important_dates SET
                        event_date = %s,
                        event_name = %s,
                        responsible_staff_id = %s,
                        event_info = %s,
                        recurrence = %s
                    WHERE id = %s
                """, (
                    event_date,
                    event_name,
                    responsible_id,
                    event_info,
                    recurrence,
                    self.event_id
                ))
                self.conn.commit()
                QMessageBox.information(self, "Успех", "Изменения сохранены")
                self.accept()
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изменения: {str(e)}")

    def delete_event(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            "Вы уверены, что хотите удалить это событие?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            with self.conn.cursor() as cur:
                cur.execute("DELETE FROM important_dates WHERE id = %s", (self.event_id,))
                self.conn.commit()
                QMessageBox.information(self, "Успех", "Событие удалено")
                self.accept()
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить событие: {str(e)}")

    def show_organization_info(self):
        from partnerInfo_d import PartnerInfoDialog
        dialog = PartnerInfoDialog(self.organization_id, parent=self)
        dialog.exec_()