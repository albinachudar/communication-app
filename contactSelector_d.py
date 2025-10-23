from PyQt5 import QtWidgets, uic
from db import connect_db


class ContactSelectorDialog(QtWidgets.QDialog):
    def __init__(self, org_id=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выберите контактное лицо")
        self.layout = QtWidgets.QVBoxLayout(self)

        self.list_widget = QtWidgets.QListWidget()
        self.button_box = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )

        self.layout.addWidget(self.list_widget)
        self.layout.addWidget(self.button_box)

        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        self.org_id = org_id
        self.contacts = []
        self.load_contacts()

    def load_contacts(self):
        conn = connect_db()
        if not conn:
            return
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT name_cp, phone_cp FROM contact_persons WHERE org_id = %s", (self.org_id,))
                self.contacts = cur.fetchall()
                for name, phone in self.contacts:
                    self.list_widget.addItem(f"{name} ({phone})")
        finally:
            if conn:
                conn.close()

    def get_selected_contact(self):
        selected = self.list_widget.currentItem()
        if selected:
            text = selected.text()
            parts = text.split(" (")
            name = parts[0]
            phone = parts[1][:-1] if len(parts) > 1 else ""
            return name, phone
        return None