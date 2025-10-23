import sys

from PyQt5 import QtCore, QtGui, QtWidgets, uic
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QColor, QTextCharFormat
from PyQt5.QtWidgets import QTableWidgetItem

import resourses_rc  # импорт ресурсов

from addNegot_d import AddNegotDialog
from addPart_d import AddPartnerDialog
from auth_d import AuthDialog
from db import connect_db
from eventInfo_d import EventInfoDialog
from negotInfo_d import NegotInfoDialog
from partnerInfo_d import PartnerInfoDialog
from profile_d import ProfileDialog
from registration_d import RegistrationDialog
from time_functions import generate_recurring_events_forever


class MyWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("ui/comm.ui", self)
        
        self.setCentralWidget(self.tabWidget)
        self.tabWidget.setCurrentIndex(0)
    
        self.current_user = None
    
        # курсор для всех QPushButton
        for btn in self.findChildren(QtWidgets.QPushButton):
            btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))

        self.conn = connect_db()
        if not self.conn:
            QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            
        self.set_login_button()
        self.events_by_date = {}  # {QDate: [row_numbers]}
        self.load_upcoming_events()
        self.setup_calendar_highlights()
        self.generate_initial_recurring_events()        
        
        # Привязываем события для кнопок
        self.partInfoBtn.clicked.connect(self.open_partners_info)
        self.discBtn.clicked.connect(self.open_discussions_tab)
        self.searchBtn.clicked.connect(self.search_partners)
        self.lineEdit.returnPressed.connect(self.search_partners)  # поиск по Enter
        self.pushButton_4.clicked.connect(self.return_to_main_tab)
        self.pushButton_5.clicked.connect(self.return_to_main_tab)
        self.addPartBtn.clicked.connect(self.open_add_partner_dialog)
        self.pushButton_2.clicked.connect(self.open_add_negot_dialog)
        # Привязываем обработчик двойного клика по таблице событий
        self.tableWidget.cellDoubleClicked.connect(self.open_event_info_dialog)
        self.calendarWidget.clicked.connect(self.handle_calendar_click)
        self.userBtn.mousePressEvent = self.handle_profile_click
        
    def open_event_info_dialog(self, row, column):
        """Открывает диалог информации о событии при двойном клике"""
        item = self.tableWidget.item(row, 3)
        if not item:
            return

        event_id = int(item.text())

        dialog = EventInfoDialog(event_id, self.conn)
        dialog.exec_()
    
    def generate_initial_recurring_events(self):
        """Генерирует повторяющиеся события на 3 года вперёд"""
        conn = connect_db()
        if not conn:
            print("Нет подключения к БД")
            return

        generate_recurring_events_forever(conn)

    def load_upcoming_events(self):
        conn = connect_db()
        if not conn:
            return

        try:
            from datetime import datetime, timedelta
            today = datetime.today().date()
            one_year_later = today + timedelta(days=365)

            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        d.id,
                        d.event_date,
                        r.short_name,
                        d.event_name
                    FROM important_dates d
                    JOIN requisites r ON d.organization_id = r.organization_id
                    WHERE d.event_date BETWEEN %s AND %s
                    ORDER BY d.event_date
                """, (today, one_year_later))

                rows = cur.fetchall()

                self.tableWidget.setColumnCount(4)
                self.tableWidget.setColumnHidden(3, True)

                self.tableWidget.setRowCount(0)
                self.events_by_date.clear()

                for row_idx, (event_id, event_date, org_name, event_name) in enumerate(rows):
                    self.tableWidget.insertRow(row_idx)
                    self.tableWidget.setItem(row_idx, 0, QTableWidgetItem(str(event_date)))
                    self.tableWidget.setItem(row_idx, 1, QTableWidgetItem(org_name))
                    self.tableWidget.setItem(row_idx, 2, QTableWidgetItem(event_name))
                    self.tableWidget.setItem(row_idx, 3, QTableWidgetItem(str(event_id)))

                    q_date = QtCore.QDate(event_date.year, event_date.month, event_date.day)
                    if q_date not in self.events_by_date:
                        self.events_by_date[q_date] = []
                    self.events_by_date[q_date].append(row_idx)

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить события: {str(e)}")
        finally:
            conn.close()
        
    def setup_calendar_highlights(self):
        """Подсвечивает даты событий в календаре"""
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(71, 153, 227))

        for q_date in self.events_by_date.keys():
            self.calendarWidget.setDateTextFormat(q_date, fmt)
        
    def handle_calendar_click(self, q_date):
        """
        Обработчик клика по дате в календаре — выделяет все строки с этой датой
        """
        if q_date in self.events_by_date:
            self.tableWidget.clearSelection()
            for row in self.events_by_date[q_date]:
                self.tableWidget.selectRow(row)
            self.tableWidget.scrollToItem(self.tableWidget.item(self.events_by_date[q_date][0], 0))
        
    def return_to_main_tab(self):
        """Возвращает на главную вкладку"""
        self.tabWidget.setCurrentIndex(0)

    def open_partners_info(self):
        self.tabWidget.setCurrentWidget(self.part_info_tab)
        self.load_partners_to_table()

        if not hasattr(self, '_partner_signal_connected'):
            self.partnersTable.cellDoubleClicked.connect(self.show_partner_info)
            self._partner_signal_connected = True
    
    def open_discussions_tab(self):
        self.tabWidget.setCurrentWidget(self.disc_tab)
        if not hasattr(self, '_discussions_initialized'):
            self.init_discussions_tab()
            self._discussions_initialized = True

        self.organizationEdit.clear()
        self.negotiationsTable.setRowCount(0)
        self.organizationPopup.clear()
        for _, name in self.original_items:
            self.organizationPopup.addItem(name)

        self.organizationEdit.setFocus()

    def set_login_button(self):
        """Обновляет текст кнопки в зависимости от статуса входа"""
        if self.current_user:
            surname = self.current_user.get('surname', '')
            name = self.current_user.get('name', '')
            self.userBtn.setText(f"{surname} {name}".strip())
        else:
            self.userBtn.setText("Войти")

    def handle_profile_click(self, event):
        """Изменяет открываемые диалоги при нажатии на userBtn"""
        if self.current_user:
            self.open_profile(event)
        else:
            self.open_auth(event)

    def login_successful(self, user_data):
        """Вызывается после успешного входа"""
        self.current_user = user_data
        self.set_login_button()
        self.label.setText(f"Добро пожаловать, {self.current_user['name']}!")

    def open_profile(self, event):
        dialog = ProfileDialog(self.current_user, self)
        result = dialog.exec_()
        if result == QtWidgets.QDialog.Accepted:
            self.logout()

    def open_auth(self, event):
        dialog = AuthDialog(self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            user_data = dialog.get_user_data()
            if user_data:
                self.login_successful(user_data)

    def logout(self):
        """Выход из аккаунта"""
        self.current_user = None
        self.set_login_button()
        self.label.setText("Добро пожаловать!")

    def load_partners_to_table(self):
        """Загружает список партнеров из БД"""
        conn = None
        try:
            conn = connect_db()
            if not conn:
                QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к БД")
                return

            with conn.cursor() as cur:
                cur.execute("""
                            SELECT 
                                oi.organization_id,
                                oi.full_name,
                                oi.communication_area,
                                STRING_AGG(cp.name_cp, ', ') AS contact_persons,
                                STRING_AGG(cp.phone_cp, ', ') AS contact_phones
                            FROM organization_info oi
                            LEFT JOIN contact_persons cp ON cp.org_id = oi.organization_id
                            GROUP BY oi.organization_id, oi.full_name, oi.communication_area
                            ORDER BY oi.full_name;
                        """)
                self.partners_data = cur.fetchall()

            self.partnersTable.setRowCount(0)
            headers = ["Название", "Сфера деятельности", "Контактное лицо", "Телефон", "ID"]
            if self.partnersTable.columnCount() < len(headers):
                self.partnersTable.setColumnCount(len(headers))
                self.partnersTable.setHorizontalHeaderLabels(headers)
                self.partnersTable.setColumnHidden(4, True)

            for row, (org_id, name, area, contact, phone) in enumerate(self.partners_data):
                self.partnersTable.insertRow(row)
                self.partnersTable.setItem(row, 0, QtWidgets.QTableWidgetItem(name or ""))
                self.partnersTable.setItem(row, 1, QtWidgets.QTableWidgetItem(area or ""))
                self.partnersTable.setItem(row, 2, QtWidgets.QTableWidgetItem(contact or ""))
                self.partnersTable.setItem(row, 3, QtWidgets.QTableWidgetItem(phone or ""))
                self.partnersTable.setItem(row, 4, QtWidgets.QTableWidgetItem(str(org_id)))

            self.partnersTable.resizeColumnsToContents()

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить список партнеров:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def show_partner_info(self, row, column):
        """Показывает диалог с информацией о партнере"""
        try:
            if column == 0:
                org_id_item = self.partnersTable.item(row, 4)
                if not org_id_item:
                    raise Exception("ID организации не найден")
                org_id = int(org_id_item.text())

                dialog = PartnerInfoDialog(org_id, self)
                result = dialog.exec_()
            
                if result == 999:
                    self.search_partners()
                elif result == QtWidgets.QDialog.Accepted:
                    self.search_partners()

        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Ошибка",
                f"Не удалось открыть информацию о партнере:\n{str(e)}"
            )

    def search_partners(self):
        """Поиск партнеров по названию с выводом всех контактных лиц"""
        search_text = self.lineEdit.text().strip()
        if not search_text:
            self.load_partners_to_table()
            return

        conn = None
        try:
            conn = connect_db()
            if not conn:
                QtWidgets.QMessageBox.critical(self, "Ошибка", "Нет подключения к БД")
                return

            with conn.cursor() as cur:
                search_pattern = f"%{search_text}%"
                cur.execute("""
                    SELECT 
                        oi.organization_id,
                        oi.full_name,
                        oi.communication_area,
                        STRING_AGG(cp.name_cp, ', ') AS contact_persons,
                        STRING_AGG(cp.phone_cp, ', ') AS contact_phones
                    FROM organization_info oi
                    LEFT JOIN contact_persons cp ON cp.org_id = oi.organization_id
                    WHERE oi.full_name ILIKE %s
                    GROUP BY oi.organization_id, oi.full_name, oi.communication_area
                    ORDER BY oi.full_name;
                """, (search_pattern,))

                partners = cur.fetchall()
                self.update_partners_table(partners)

        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                "Ошибка",
                f"Не удалось выполнить поиск:\n{str(e)}"
            )
        finally:
            if conn:
                conn.close()

    def update_partners_table(self, partners_data):
        table = self.partnersTable
        table.setRowCount(0)

        headers = ["Название", "Сфера", "Контактные лица", "Телефоны", "ID"]
        if table.columnCount() < len(headers):
            table.setColumnCount(len(headers))
            table.setHorizontalHeaderLabels(headers)
            table.setColumnHidden(4, True)

        for row, (org_id, name, area, contacts, phones) in enumerate(partners_data):
            table.insertRow(row)
            table.setItem(row, 0, QtWidgets.QTableWidgetItem(name or ""))
            table.setItem(row, 1, QtWidgets.QTableWidgetItem(area or ""))
            table.setItem(row, 2, QtWidgets.QTableWidgetItem(contacts or ""))
            table.setItem(row, 3, QtWidgets.QTableWidgetItem(phones or ""))
            table.setItem(row, 4, QtWidgets.QTableWidgetItem(str(org_id)))

        table.resizeColumnsToContents()

    def open_add_partner_dialog(self):
        """Открывает диалог добавления нового партнера"""
        dialog = AddPartnerDialog(self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.search_partners()

    def init_discussions_tab(self):
        try:
            conn = connect_db()
            if not conn:
                return
            with conn.cursor() as cur:
                cur.execute("SELECT organization_id, short_name FROM requisites ORDER BY short_name")
                self.all_organizations = cur.fetchall()

            self.original_items = self.all_organizations.copy()
            self.org_names = [org[1] for org in self.original_items]
            self.org_name_to_id = {org[1]: org[0] for org in self.original_items}

            self.organizationEdit.setPlaceholderText("Введите название организации...")
            self.organizationEdit.textEdited.connect(self.on_text_edited)
            self.organizationEdit.returnPressed.connect(self.handle_enter_pressed)

            self.organizationPopup.itemClicked.connect(self.handle_item_clicked)

            self.organizationEdit.mousePressEvent = lambda e: self.show_full_list()
            
            self.negotiationsTable.cellDoubleClicked.connect(self.show_negotiation_info)

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные:\n{str(e)}")
        finally:
            if conn:
                conn.close()

    def get_selected_org_id(self):
        name = self.organizationEdit.text().strip()
        return self.org_name_to_id.get(name)

    def handle_item_clicked(self, item):
        if item.text() == "Не найдено":
            return
        self.organizationEdit.setText(item.text())
        self.organizationPopup.hide()
        self.load_negotiations()
    
    def show_full_list(self, event=None):
        self.organizationPopup.clear()
        for _, name in self.original_items:
            self.organizationPopup.addItem(name)

        self.organizationPopup.move(self.organizationEdit.mapToGlobal(self.organizationEdit.rect().bottomLeft()))
        self.organizationPopup.resize(self.organizationEdit.width(), 150)
        if not self.organizationPopup.isVisible():
            self.organizationPopup.show()
        
    def on_text_edited(self, text):
        if hasattr(self, '_filter_timer'):
            self._filter_timer.stop()
        self._filter_timer = QTimer()
        self._filter_timer.setSingleShot(True)
        self._filter_timer.timeout.connect(lambda: self.filter_popup(text))
        self._filter_timer.start(300)  # Задержка для фильтрации
    
    def filter_popup(self, text):
        self.organizationPopup.blockSignals(True)
        self.organizationPopup.clear()

        if not text:
            for _, name in self.original_items:
                self.organizationPopup.addItem(name)
            self.organizationPopup.show()
            self.organizationPopup.blockSignals(False)
            return

        filtered = [name for _, name in self.original_items if text.lower() in name.lower()]
        if not filtered:
            self.organizationPopup.addItem("Не найдено")
        else:
            for name in filtered:
                self.organizationPopup.addItem(name)

        self.organizationPopup.show()
        self.organizationPopup.blockSignals(False)
        
    def handle_enter_pressed(self):
        self.organizationPopup.hide()

        selected_text = self.organizationEdit.text().strip()
        if selected_text and selected_text not in [item[1] for item in self.original_items]:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите организацию из списка.")
            return

        self.load_negotiations()
    
    def load_negotiations(self):
        try:
            selected_org_name = self.organizationEdit.text().strip()
            selected_org_id = self.org_name_to_id.get(selected_org_name)

            if not selected_org_id:
                self.negotiationsTable.setRowCount(0)
                return

            conn = connect_db()
            if not conn:
                self.negotiationsTable.setRowCount(0)
                return

            try:
                with conn.cursor() as cur:
                    query = """SELECT
                            n.id,
                            n.negotiation_date,
                            n.topic,
                            n.cp_name AS contact_person,
                            e.surname || ' ' || e.name AS employee,
                            n.result
                        FROM negotiations n
                        LEFT JOIN employees e ON n.employee_id = e.id
                        WHERE n.organization_id = %s"""
                    cur.execute(query, (selected_org_id,))
                    negotiations = cur.fetchall()

                self.negotiationsTable.setRowCount(len(negotiations))

                if self.negotiationsTable.columnCount() < 6:
                    headers = ["ID", "Дата", "Тема", "Контактное лицо", "Сотрудник", "Результат"]
                    self.negotiationsTable.setColumnCount(6)
                    self.negotiationsTable.setHorizontalHeaderLabels(headers)
                    self.negotiationsTable.setColumnHidden(0, True)

                self.negotiationsTable.setRowCount(len(negotiations))

                for row, (neg_id, date, topic, contact, employee, result) in enumerate(negotiations):

                    self.negotiationsTable.setItem(row, 0, QTableWidgetItem(str(neg_id)))  # ID
                    self.negotiationsTable.setItem(row, 1, QTableWidgetItem(str(date) if date else ""))
                    self.negotiationsTable.setItem(row, 2, QTableWidgetItem(topic or ""))
                    self.negotiationsTable.setItem(row, 3, QTableWidgetItem(contact or ""))
                    self.negotiationsTable.setItem(row, 4, QTableWidgetItem(employee or ""))
                    self.negotiationsTable.setItem(row, 5, QTableWidgetItem(result or ""))

            finally:
                if conn:
                    conn.close()
        except Exception as e:
            print("Ошибка", f"Ошибка загрузки переговоров:\n{str(e)}")
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки переговоров:\n{str(e)}")

    def open_add_negot_dialog(self):
        selected_org_name = self.organizationEdit.text().strip()
        selected_org_id = self.org_name_to_id.get(selected_org_name)

        if not selected_org_id:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите организацию из списка.")
            return

        dialog = AddNegotDialog(organization_id=selected_org_id, parent=self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.load_negotiations()
            
    def show_negotiation_info(self, row, column):
        item = self.negotiationsTable.item(row, 0)
        if not item:
            return
        negotiation_id = int(item.text())
        dialog = NegotInfoDialog(negotiation_id, self)
        dialog_result = dialog.exec_()
        if dialog_result == QtWidgets.QDialog.Accepted or dialog_result == QtWidgets.QDialog.Rejected:
            self.load_negotiations()
            
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MyWindow()
    window.show()
    sys.exit(app.exec_())