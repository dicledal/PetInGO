import os
import sys
from PyQt5 import QtWidgets, QtCore, uic
from PyQt5.QtCore import QSettings
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QMessageBox, QCheckBox

from database import Database

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class RegisterWindow(QtWidgets.QWidget):
    def __init__(self, db, login_window):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "kayıt.ui"), self)
        self.db = db
        self.login_window = login_window

        self.btn_sec_sahip.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(1))
        self.btn_sec_vet.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(2))
        self.btn_geri_login.clicked.connect(self.go_back_to_login)

        self.btn_sahip_geri.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
        self.btn_vet_geri.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))

        self.btn_sahip_kayit.clicked.connect(self.handle_owner_register)
        self.btn_vet_kayit.clicked.connect(self.handle_vet_register)

    def handle_owner_register(self):
        ad = self.txt_sahip_ad.text().strip()
        email = self.txt_sahip_email.text().strip()
        tel = self.txt_sahip_tel.text().strip()
        sifre = self.txt_sahip_sifre.text()

        if not ad or not email or not tel or not sifre:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen tüm alanları doldurun.")
            return

        if len(sifre) < 4:
            QMessageBox.warning(self, "Zayıf Şifre", "Şifreniz en az 4 karakter olmalıdır.")
            return

        ok, msg = self.db.register_user("owner", ad, email, tel, sifre)
        if ok:
            QMessageBox.information(self, "Başarılı", msg)
            self.clear_inputs()
            self.go_back_to_login()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def handle_vet_register(self):
        ad = self.txt_vet_ad.text().strip()
        klinik = self.txt_vet_klinik.text().strip()
        sicil = self.txt_vet_sicil.text().strip()
        email = self.txt_vet_email.text().strip()
        tel = self.txt_vet_tel.text().strip()
        sifre = self.txt_vet_sifre.text()

        if not ad or not klinik or not sicil or not email or not tel or not sifre:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen tüm veteriner ve klinik bilgilerini doldurun.")
            return

        if len(sifre) < 4:
            QMessageBox.warning(self, "Zayıf Şifre", "Şifreniz en az 4 karakter olmalıdır.")
            return

        ok, msg = self.db.register_user(
            "vet", ad, email, tel, sifre, clinic_name=klinik, license_no=sicil
        )
        if ok:
            QMessageBox.information(self, "Başarılı", msg)
            self.clear_inputs()
            self.go_back_to_login()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def clear_inputs(self):
        for field in [
            self.txt_sahip_ad, self.txt_sahip_email, self.txt_sahip_tel, self.txt_sahip_sifre,
            self.txt_vet_ad, self.txt_vet_klinik, self.txt_vet_sicil,
            self.txt_vet_email, self.txt_vet_tel, self.txt_vet_sifre
        ]:
            field.clear()
        self.stackedWidget.setCurrentIndex(0)

    def go_back_to_login(self):
        self.stackedWidget.setCurrentIndex(0)
        self.hide()
        self.login_window.show()


class ForgotPasswordWindow(QtWidgets.QWidget):
    def __init__(self, db, login_window):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "şifremi_unuttum.ui"), self)
        self.db = db
        self.login_window = login_window

        self.btn_sifre_guncelle.clicked.connect(self.handle_reset)
        self.btn_geri_don.clicked.connect(self.go_back_to_login)

    def handle_reset(self):
        email = self.txt_email.text().strip()
        tel = self.txt_telefon.text().strip()
        yeni_sifre = self.txt_yeni_sifre.text()
        yeni_sifre_tekrar = self.txt_yeni_sifre_tekrar.text()

        if not email or not tel or not yeni_sifre or not yeni_sifre_tekrar:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen tüm alanları eksiksiz doldurun.")
            return

        if yeni_sifre != yeni_sifre_tekrar:
            QMessageBox.warning(self, "Uyuşmazlık", "Yeni şifreler birbiriyle eşleşmiyor.")
            return

        if len(yeni_sifre) < 4:
            QMessageBox.warning(self, "Zayıf Şifre", "Yeni şifreniz en az 4 karakter olmalıdır.")
            return

        ok, msg = self.db.reset_password(email, tel, yeni_sifre)
        if ok:
            QMessageBox.information(self, "Şifre Güncellendi", msg)
            self.txt_email.clear()
            self.txt_telefon.clear()
            self.txt_yeni_sifre.clear()
            self.txt_yeni_sifre_tekrar.clear()
            self.go_back_to_login()
        else:
            QMessageBox.critical(self, "Doğrulama Hatası", msg)

    def go_back_to_login(self):
        self.hide()
        self.login_window.show()


class LoginWindow(QtWidgets.QWidget):
    def __init__(self, db):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "login.ui"), self)
        self.db = db
        self.settings = QSettings("PetInGO", "LoginPreferences")

        logo_path = os.path.join(BASE_DIR, "assets", "logo.png")
        if os.path.exists(logo_path):
            self.lbl_logo.setPixmap(QPixmap(logo_path))

        # Her iki sekmeye "Beni Hatırla" onay kutusu ekle
        chk_style = "QCheckBox { color: #576574; font-size: 12px; font-weight: bold; padding: 2px 0; }"
        self.chk_sahip_hatirla = QCheckBox("Beni Hatırla")
        self.chk_sahip_hatirla.setStyleSheet(chk_style)
        self.sahipLayout.insertWidget(2, self.chk_sahip_hatirla)

        self.chk_vet_hatirla = QCheckBox("Beni Hatırla")
        self.chk_vet_hatirla.setStyleSheet(chk_style)
        self.vetLayout.insertWidget(2, self.chk_vet_hatirla)

        self.register_win = RegisterWindow(self.db, self)
        self.forgot_win = ForgotPasswordWindow(self.db, self)
        self.dashboard_win = None

        self.btn_sahip_giris.clicked.connect(self.handle_owner_login)
        self.btn_vet_giris.clicked.connect(self.handle_vet_login)
        self.btn_kayit_ol.clicked.connect(self.open_register)
        self.btn_sifremi_unuttum.clicked.connect(self.open_forgot)

        self.txt_sahip_sifre.returnPressed.connect(self.handle_owner_login)
        self.txt_vet_sifre.returnPressed.connect(self.handle_vet_login)

        self.load_saved_credentials()

    def load_saved_credentials(self):
        if self.settings.value("owner_remember", False, type=bool):
            self.txt_sahip_email.setText(self.settings.value("owner_email", "", type=str))
            self.txt_sahip_sifre.setText(self.settings.value("owner_pass", "", type=str))
            self.chk_sahip_hatirla.setChecked(True)

        if self.settings.value("vet_remember", False, type=bool):
            self.txt_vet_email.setText(self.settings.value("vet_identifier", "", type=str))
            self.txt_vet_sifre.setText(self.settings.value("vet_pass", "", type=str))
            self.chk_vet_hatirla.setChecked(True)

        last_tab = self.settings.value("last_tab", 0, type=int)
        self.tabWidget.setCurrentIndex(last_tab)

    def handle_owner_login(self):
        email = self.txt_sahip_email.text().strip()
        sifre = self.txt_sahip_sifre.text()

        if not email or not sifre:
            QMessageBox.warning(self, "Eksik Bilgi", "E-posta ve şifrenizi girin.")
            return

        user = self.db.login_user("owner", email, sifre)
        if user:
            self.settings.setValue("last_tab", 0)
            if self.chk_sahip_hatirla.isChecked():
                self.settings.setValue("owner_remember", True)
                self.settings.setValue("owner_email", email)
                self.settings.setValue("owner_pass", sifre)
            else:
                self.settings.setValue("owner_remember", False)
                self.settings.remove("owner_email")
                self.settings.remove("owner_pass")
                self.txt_sahip_sifre.clear()

            from owner_dashboard import OwnerDashboardWindow
            self.dashboard_win = OwnerDashboardWindow(self.db, user, self)
            self.hide()
            self.dashboard_win.show()
        else:
            QMessageBox.critical(self, "Giriş Başarısız", "E-posta adresi veya şifre hatalı.")

    def handle_vet_login(self):
        identifier = self.txt_vet_email.text().strip()
        sifre = self.txt_vet_sifre.text()

        if not identifier or not sifre:
            QMessageBox.warning(self, "Eksik Bilgi", "Kurumsal e-posta/sicil no ve şifrenizi girin.")
            return

        user = self.db.login_user("vet", identifier, sifre)
        if user:
            self.settings.setValue("last_tab", 1)
            if self.chk_vet_hatirla.isChecked():
                self.settings.setValue("vet_remember", True)
                self.settings.setValue("vet_identifier", identifier)
                self.settings.setValue("vet_pass", sifre)
            else:
                self.settings.setValue("vet_remember", False)
                self.settings.remove("vet_identifier")
                self.settings.remove("vet_pass")
                self.txt_vet_sifre.clear()

            from vet_dashboard import VetDashboardWindow
            self.dashboard_win = VetDashboardWindow(self.db, user, self)
            self.hide()
            self.dashboard_win.show()
        else:
            QMessageBox.critical(self, "Giriş Başarısız", "Veteriner bilgileri veya şifre hatalı.")

    def open_register(self):
        self.hide()
        self.register_win.show()

    def open_forgot(self):
        self.hide()
        self.forgot_win.show()


if __name__ == "__main__":
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication(sys.argv)
    db = Database()
    window = LoginWindow(db)
    window.show()
    sys.exit(app.exec_())
