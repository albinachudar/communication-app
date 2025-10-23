from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QDialog, QMessageBox
from PyQt5.uic import loadUi


class ProfileDialog(QDialog):
    def __init__(self, user_data, parent=None):
        super().__init__(parent)
        loadUi("ui/profile.ui", self)

        self.user_data = user_data

        self.label_3.setText(user_data['surname'])
        self.label_5.setText(user_data['name'])
        self.label_7.setText(user_data.get('patronymic', ''))
        self.label_8.setText(user_data['login'])
        self.label_10.setText(user_data.get('position', ''))

        self.pushButton.clicked.connect(self.logout)

    def logout(self):
        self.reject()
        self.done(QtWidgets.QDialog.Accepted)