from PyQt5 import QtWidgets, uic, QtCore
from PyQt5.QtWidgets import QDialog, QCalendarWidget, QTableWidgetItem
from PyQt5.QtGui import QTextCharFormat, QColor
from PyQt5.QtCore import Qt
from addEvent_d import AddEventDialog
from eventInfo_d import EventInfoDialog


class ImportantDatesDialog(QDialog):
    def __init__(self, organization_id, conn):
        super().__init__()
        uic.loadUi("ui/importantDates.ui", self)

        self.organization_id = organization_id
        self.conn = conn
        self.events = []

        self.calendarWidget.clicked.connect(self.handle_calendar_click)
        self.pushButton.clicked.connect(self.open_add_event_dialog)
        self.pushButton_2.clicked.connect(self.delete_selected_event)

        self.load_events()
        self.setup_calendar()

    def load_events(self):
        """Загружает события из БД и обновляет таблицу"""
        if not self.conn:
            QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к БД")
            return

        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT event_date, event_name, recurrence
                    FROM important_dates 
                    WHERE organization_id = %s
                """, (self.organization_id,))
                self.events = cur.fetchall()

                self.tableWidget.setRowCount(0)

                for row_idx, (event_date, event_name, recurrence) in enumerate(self.events):
                    self.tableWidget.insertRow(row_idx)
                    self.tableWidget.setItem(row_idx, 0, QTableWidgetItem(str(event_date)))
                    self.tableWidget.setItem(row_idx, 1, QTableWidgetItem(event_name))
                    self.tableWidget.setItem(row_idx, 2, QTableWidgetItem(recurrence))
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить события: {str(e)}")

    def setup_calendar(self):
        """Подсвечивает даты событий на календаре"""
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(71, 153, 227))

        for event_date, _, _ in self.events:
            q_date = QtCore.QDate(event_date.year, event_date.month, event_date.day)
            self.calendarWidget.setDateTextFormat(q_date, fmt)

    def open_add_event_dialog(self):
        dialog = AddEventDialog(organization_id=self.organization_id, conn=self.conn)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.load_events()
            self.setup_calendar()

    def delete_selected_event(self):
        selected_row = self.tableWidget.currentRow()
        if selected_row < 0:
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Удаление события",
            "Вы уверены, что хотите удалить выбранное событие?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return

        try:
            event_date_str = self.tableWidget.item(selected_row, 0).text()
            event_name = self.tableWidget.item(selected_row, 1).text()

            with self.conn.cursor() as cur:
                cur.execute("""
                    DELETE FROM important_dates
                    WHERE organization_id = %s AND event_date = %s AND event_name = %s
                """, (self.organization_id, event_date_str, event_name))
                self.conn.commit()

            self.tableWidget.removeRow(selected_row)
            self.setup_calendar()
        except Exception as e:
            self.conn.rollback()
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось удалить событие: {str(e)}")

    def open_event_info(self, item):
        selected_row = self.tableWidget.currentRow()
        if selected_row < 0:
            return

        event_date_str = self.tableWidget.item(selected_row, 0).text()
        event_name = self.tableWidget.item(selected_row, 1).text()

        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT id FROM important_dates
                    WHERE organization_id = %s AND event_date = %s AND event_name = %s
                """, (self.organization_id, event_date_str, event_name))
                result = cur.fetchone()
                if result:
                    event_id = result[0]
                    dialog = EventInfoDialog(event_id, self.conn)
                    dialog.exec_()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось открыть событие: {str(e)}")
            
    def handle_calendar_click(self, q_date):
        """
        Обработчик клика по дате в календаре — выделяет соответствующую строку в таблице
        """
        selected_date_str = q_date.toString("yyyy-MM-dd")

        for row in range(self.tableWidget.rowCount()):
            item = self.tableWidget.item(row, 0)
            if item and item.text() == selected_date_str:
                self.tableWidget.selectRow(row)
                self.tableWidget.scrollToItem(item)
                break