import os
import csv
from datetime import datetime
from PyQt5 import QtWidgets, uic
from PyQt5.QtCore import QDate, QTime, Qt
from PyQt5.QtGui import QPixmap, QKeySequence, QColor
from PyQt5.QtWidgets import (
    QMessageBox, QTableWidgetItem, QInputDialog, QFileDialog, QHeaderView,
    QDialog, QVBoxLayout, QLabel, QDateEdit, QTimeEdit, QLineEdit,
    QDialogButtonBox, QDoubleSpinBox, QHBoxLayout
)

from models import User, MedicalRecord

try:
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class ProposeDateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Alternatif Randevu Tarihi Öner")
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Önerilen Yeni Tarih:"))
        self.date_edit = QDateEdit(QDate.currentDate().addDays(1))
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        layout.addWidget(self.date_edit)

        layout.addWidget(QLabel("Önerilen Yeni Saat:"))
        self.time_edit = QTimeEdit(QTime(11, 0))
        self.time_edit.setDisplayFormat("HH:mm")
        layout.addWidget(self.time_edit)

        layout.addWidget(QLabel("Hayvan Sahibine Not (İsteğe Bağlı):"))
        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("Örn: Öğleden sonra müsaitiz...")
        layout.addWidget(self.note_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Öneriyi Gönder")
        buttons.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return (
            self.date_edit.date().toString("yyyy-MM-dd"),
            self.time_edit.time().toString("HH:mm"),
            self.note_edit.text().strip(),
        )


class VetDashboardWindow(QtWidgets.QWidget):
    def __init__(self, db, user_data, login_window):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "vet_sayfa.ui"), self)
        self.db = db
        self.user = user_data
        self.vet_model = User.from_dict(user_data)
        self.login_window = login_window
        self.selected_owner_id = None

        logo_path = os.path.join(BASE_DIR, "assets", "logo.png")
        if os.path.exists(logo_path):
            self.lbl_logo.setPixmap(QPixmap(logo_path))

        self.date_sonraki_asi.setDate(QDate.currentDate().addMonths(1))

        # Aşı & Muayene formunun içine sabit "İşlem Ücreti (₺)" kutucuğu ekle
        self.spin_islem_ucreti = QDoubleSpinBox()
        self.spin_islem_ucreti.setRange(0.0, 100000.0)
        self.spin_islem_ucreti.setDecimals(0)
        self.spin_islem_ucreti.setValue(450.0)
        self.spin_islem_ucreti.setSuffix(" ₺")
        self.spin_islem_ucreti.setStyleSheet(
            "QDoubleSpinBox { background-color: #ffffff; border: 1.5px solid #dce3ec; "
            "border-radius: 10px; padding: 6px 10px; color: #2c3e50; font-size: 13px; font-weight: bold; }"
        )
        fee_row = QHBoxLayout()
        fee_lbl = QLabel("İşlem Ücreti:")
        fee_lbl.setStyleSheet("color: #576574; font-size: 13px; font-weight: bold;")
        fee_row.addWidget(fee_lbl)
        fee_row.addWidget(self.spin_islem_ucreti)
        if self.btn_asi_kaydet.parentWidget() and self.btn_asi_kaydet.parentWidget().layout():
            parent_layout = self.btn_asi_kaydet.parentWidget().layout()
            idx = parent_layout.indexOf(self.btn_asi_kaydet)
            if idx >= 0:
                parent_layout.insertLayout(idx, fee_row)

        # Aşı/Muayene tablosuna ayrı "Ücret" sütunu ekle
        self.tbl_asi_kayitlari.setColumnCount(6)
        self.tbl_asi_kayitlari.setHorizontalHeaderLabels(
            ["Tarih", "Hasta", "İşlem / Aşı", "Sonraki Tarih", "Ücret", "Hekim Notu"]
        )

        self.menu_buttons = [
            self.btn_menu_anasayfa,
            self.btn_menu_hastalar,
            self.btn_menu_randevular,
            self.btn_menu_asi,
            self.btn_menu_mesajlar,
            self.btn_menu_profil,
        ]
        self.btn_menu_anasayfa.clicked.connect(lambda: self.switch_page(0))
        self.btn_menu_hastalar.clicked.connect(lambda: self.switch_page(1))
        self.btn_menu_randevular.clicked.connect(lambda: self.switch_page(2))
        self.btn_menu_asi.clicked.connect(lambda: self.switch_page(3))
        self.btn_menu_mesajlar.clicked.connect(lambda: self.switch_page(4))
        self.btn_menu_profil.clicked.connect(lambda: self.switch_page(5))
        self.btn_cikis.clicked.connect(self.logout)

        self.btn_hizli_ekle.clicked.connect(lambda: self.switch_page(3))
        self.txt_arama.textChanged.connect(self.filter_patients)
        self.btn_yeni_hasta.clicked.connect(self.add_patient_dialog)

        self.btn_randevu_onayla.setText("✅ Randevuyu Onayla")
        self.btn_randevu_iptal.setText("❌ Reddet / Yeni Gün Öner")
        self.btn_randevu_onayla.clicked.connect(lambda: self.change_appointment_status("Onaylandı"))
        self.btn_randevu_iptal.clicked.connect(self.reject_or_propose_appointment)

        self.tbl_tum_randevular.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl_tum_randevular.customContextMenuRequested.connect(self.show_appointment_context_menu)

        self.btn_asi_kaydet.clicked.connect(self.save_medical_record)
        self.list_sohbet_kisiler.itemClicked.connect(self.load_chat_history)
        self.btn_mesaj_gonder.clicked.connect(self.send_chat_message)
        self.txt_yeni_mesaj.returnPressed.connect(self.send_chat_message)
        self.btn_profil_kaydet.clicked.connect(self.update_profile)
        self.btn_sifre_degistir.clicked.connect(self.update_password)

        self.tbl_tum_hastalar.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl_tum_hastalar.customContextMenuRequested.connect(self.show_patient_context_menu)
        QtWidgets.QShortcut(QKeySequence("Delete"), self.tbl_tum_hastalar, self.delete_selected_patient)
        QtWidgets.QShortcut(QKeySequence("Backspace"), self.tbl_tum_hastalar, self.delete_selected_patient)

        header_style = """
        QHeaderView::section {
            background-color: #f1f4f8;
            color: #576574;
            font-weight: bold;
            font-size: 12px;
            padding: 8px 4px;
            border: none;
            border-radius: 8px;
        }
        """
        for tbl in [
            self.tbl_bugun_randevular,
            self.tbl_tum_hastalar,
            self.tbl_tum_randevular,
            self.tbl_asi_kayitlari,
        ]:
            header = tbl.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setDefaultAlignment(Qt.AlignCenter)
            header.setStyleSheet(header_style)
            tbl.setWordWrap(True)

        # Matplotlib Tür Dağılımı Pasta Grafiği
        self.chart_canvas = None
        if HAS_MATPLOTLIB:
            self.chart_frame = QtWidgets.QFrame()
            self.chart_frame.setStyleSheet(
                "background-color: #ffffff; border: 1px solid #e1e8f0; border-radius: 14px; padding: 8px;"
            )
            chart_layout = QtWidgets.QVBoxLayout(self.chart_frame)
            chart_title = QtWidgets.QLabel("📊 Klinik Hasta Tür Dağılımı")
            chart_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #2c3e50; border: none;")
            chart_layout.addWidget(chart_title)

            self.figure = Figure(figsize=(4.5, 2.3), dpi=100)
            self.figure.patch.set_facecolor("#ffffff")
            self.chart_canvas = FigureCanvas(self.figure)
            self.chart_canvas.setMinimumHeight(185)
            chart_layout.addWidget(self.chart_canvas)

            if self.page_anasayfa.layout():
                self.page_anasayfa.layout().addWidget(self.chart_frame)

        self.refresh_all_data()

    def switch_page(self, index):
        self.stackedWidget.setCurrentIndex(index)
        for i, btn in enumerate(self.menu_buttons):
            if i == index:
                btn.setStyleSheet(
                    "background-color: #2e86de; color: #ffffff; border: none; "
                    "border-radius: 10px; padding: 11px 16px; text-align: left; "
                    "font-size: 14px; font-weight: bold;"
                )
            else:
                btn.setStyleSheet(
                    "background-color: transparent; color: #576574; border: none; "
                    "border-radius: 10px; padding: 11px 16px; text-align: left; "
                    "font-size: 14px; font-weight: bold;"
                )
        self.refresh_all_data()

    def refresh_all_data(self):
        self.lbl_vet_isim.setText(self.user.get("full_name", ""))
        self.lbl_klinik_isim.setText(self.user.get("clinic_name") or "Veteriner Kliniği")
        self.txt_profil_ad.setText(self.user.get("full_name", ""))
        self.txt_profil_klinik.setText(self.user.get("clinic_name") or "")
        self.txt_profil_sicil.setText(self.user.get("license_no") or "")
        self.txt_profil_email.setText(self.user.get("email", ""))
        self.txt_profil_tel.setText(self.user.get("phone", ""))
        self.txt_profil_adres.setText(self.user.get("address") or "")

        pets = self.db.get_pets_for_vet(self.user["id"])
        appointments = self.db.get_appointments_by_vet(self.user["id"])
        records = self.db.get_medical_records_by_vet(self.user["id"])
        recent_msgs = self.db.get_recent_messages_for_vet(self.user["id"])

        today_str = datetime.now().strftime("%Y-%m-%d")
        today_apps = [a for a in appointments if a["app_date"] == today_str]

        urgent_vaccines = []
        for r in records:
            rec_obj = MedicalRecord.from_dict(r)
            days_left = rec_obj.days_until_due()
            if days_left is not None and days_left <= 7:
                urgent_vaccines.append((days_left, r))
        urgent_vaccines.sort(key=lambda x: x[0])

        self.lbl_stat1_num.setText(str(len(today_apps)))
        self.lbl_stat2_num.setText(str(len(pets)))
        self.lbl_stat3_num.setText(str(len(urgent_vaccines)))
        self.update_species_chart(pets)

        self.tbl_bugun_randevular.setRowCount(len(appointments))
        for row, a in enumerate(appointments):
            self.tbl_bugun_randevular.setItem(row, 0, QTableWidgetItem(f"{a['app_date']} {a['app_time']}"))
            self.tbl_bugun_randevular.setItem(row, 1, QTableWidgetItem(f"{a['pet_name']} ({a['pet_species']})"))
            self.tbl_bugun_randevular.setItem(row, 2, QTableWidgetItem(a["owner_name"]))
            self.tbl_bugun_randevular.setItem(row, 3, QTableWidgetItem(a.get("reason") or "-"))
            self.tbl_bugun_randevular.setItem(row, 4, QTableWidgetItem(a["status"]))

        self.list_yaklasan_asilar.clear()
        if not urgent_vaccines:
            self.list_yaklasan_asilar.addItem("✅ Önümüzdeki 7 gün içinde acil/gecikmiş aşı bulunmuyor.")
        else:
            for days_left, r in urgent_vaccines:
                if days_left < 0:
                    status_txt = f"⚠️ {abs(days_left)} gün GECİKTİ!"
                    color = QColor("#e74c3c")
                elif days_left == 0:
                    status_txt = "🔔 BUGÜN!"
                    color = QColor("#e67e22")
                else:
                    status_txt = f"⏳ {days_left} gün kaldı"
                    color = QColor("#2e86de")

                item = QtWidgets.QListWidgetItem(
                    f"💉 {r['pet_name']} - {r['title']} ({r['next_due_date']}) [{status_txt}]"
                )
                item.setForeground(color)
                self.list_yaklasan_asilar.addItem(item)

        self.list_son_mesajlar.clear()
        for m in recent_msgs[:5]:
            self.list_son_mesajlar.addItem(f"💬 {m['sender_name']}: {m['content'][:45]}...")

        self.all_pets = pets
        self.populate_pets_table(pets)
        self.cmb_asi_hasta.clear()
        self.cmb_asi_hasta.addItem("Hasta Seçiniz...", None)
        for p in pets:
            self.cmb_asi_hasta.addItem(f"{p['name']} ({p['species']} - {p['owner_name']})", p["id"])

        self.tbl_tum_randevular.setRowCount(len(appointments))
        for row, a in enumerate(appointments):
            self.tbl_tum_randevular.setItem(row, 0, QTableWidgetItem(str(a["id"])))
            self.tbl_tum_randevular.setItem(row, 1, QTableWidgetItem(f"{a['app_date']} {a['app_time']}"))
            self.tbl_tum_randevular.setItem(row, 2, QTableWidgetItem(a["pet_name"]))
            self.tbl_tum_randevular.setItem(row, 3, QTableWidgetItem(a["owner_name"]))
            self.tbl_tum_randevular.setItem(row, 4, QTableWidgetItem(a.get("reason") or "-"))
            self.tbl_tum_randevular.setItem(row, 5, QTableWidgetItem(a["status"]))

        self.tbl_asi_kayitlari.setRowCount(len(records))
        for row, r in enumerate(records):
            fee_val = r.get("fee") or 0
            self.tbl_asi_kayitlari.setItem(row, 0, QTableWidgetItem(r["record_date"]))
            self.tbl_asi_kayitlari.setItem(row, 1, QTableWidgetItem(r["pet_name"]))
            self.tbl_asi_kayitlari.setItem(row, 2, QTableWidgetItem(r["title"]))
            self.tbl_asi_kayitlari.setItem(row, 3, QTableWidgetItem(r.get("next_due_date") or "-"))
            self.tbl_asi_kayitlari.setItem(row, 4, QTableWidgetItem(f"{fee_val:.0f} ₺"))
            self.tbl_asi_kayitlari.setItem(row, 5, QTableWidgetItem(r.get("notes") or "-"))

        owners = self.db.get_owners_for_vet(self.user["id"])
        self.list_sohbet_kisiler.clear()
        for o in owners:
            item = QtWidgets.QListWidgetItem(f"👤 {o['full_name']} ({o['phone']})")
            item.setData(32, o)
            self.list_sohbet_kisiler.addItem(item)

    def update_species_chart(self, pets):
        if not HAS_MATPLOTLIB or not self.chart_canvas:
            return
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        counts = {"Kedi": 0, "Köpek": 0, "Kuş": 0}
        for p in pets:
            sp = p.get("species")
            if sp in counts:
                counts[sp] += 1

        labels = [k for k, v in counts.items() if v > 0]
        sizes = [v for v in counts.values() if v > 0]
        color_map = {"Kedi": "#2e86de", "Köpek": "#10ac84", "Kuş": "#ff9f43"}
        colors = [color_map[k] for k in labels]

        if not sizes:
            ax.text(0.5, 0.5, "Henüz kayıtlı hasta bulunmuyor", ha="center", va="center", color="#758AA2", fontsize=10)
            ax.axis("off")
        else:
            ax.pie(
                sizes,
                labels=[f"{l} ({s})" for l, s in zip(labels, sizes)],
                autopct="%1.0f%%",
                startangle=140,
                colors=colors,
                textprops={"color": "#2c3e50", "fontsize": 9, "weight": "bold"},
                wedgeprops={"edgecolor": "#ffffff", "linewidth": 2},
            )
            ax.axis("equal")

        self.figure.tight_layout()
        self.chart_canvas.draw()

    def populate_pets_table(self, pets):
        self.tbl_tum_hastalar.setRowCount(len(pets))
        for row, p in enumerate(pets):
            self.tbl_tum_hastalar.setItem(row, 0, QTableWidgetItem(str(p["id"])))
            self.tbl_tum_hastalar.setItem(row, 1, QTableWidgetItem(p["name"]))
            self.tbl_tum_hastalar.setItem(row, 2, QTableWidgetItem(f"{p['species']} / {p.get('breed') or '-'}"))
            self.tbl_tum_hastalar.setItem(row, 3, QTableWidgetItem(f"{p.get('age') or '-'} yaş / {p.get('weight') or '-'} kg"))
            self.tbl_tum_hastalar.setItem(row, 4, QTableWidgetItem(p["owner_name"]))
            self.tbl_tum_hastalar.setItem(row, 5, QTableWidgetItem(p["owner_phone"]))

    def filter_patients(self, text):
        q = text.strip().lower()
        if not q:
            self.populate_pets_table(getattr(self, "all_pets", []))
            return
        filtered = [
            p for p in getattr(self, "all_pets", [])
            if q in p["name"].lower() or q in p["owner_name"].lower() or q in (p.get("chip_no") or "").lower()
        ]
        self.populate_pets_table(filtered)

    def add_patient_dialog(self):
        owner_email, ok_mail = QInputDialog.getText(
            self, "Klinik Hasta Kaydı (1/2)", "Hayvan Sahibinin E-posta Adresi:"
        )
        if not ok_mail or not owner_email.strip():
            return

        owner_name, ok_name = QInputDialog.getText(
            self, "Klinik Hasta Kaydı (1/2)", "Hayvan Sahibinin Adı Soyadı:"
        )
        if not ok_name or not owner_name.strip():
            return

        owner_phone, ok_tel = QInputDialog.getText(
            self, "Klinik Hasta Kaydı (1/2)", "Hayvan Sahibinin Telefon Numarası:"
        )
        if not ok_tel or not owner_phone.strip():
            return

        pet_name, ok1 = QInputDialog.getText(self, "Hasta Bilgileri (2/2)", "Evcil Hayvan Adı:")
        if not ok1 or not pet_name.strip():
            return
        species, ok2 = QInputDialog.getItem(
            self, "Hasta Bilgileri (2/2)", "Tür:", ["Kedi", "Köpek", "Kuş"], 0, False
        )
        if not ok2:
            return
        breed, _ = QInputDialog.getText(self, "Hasta Bilgileri (2/2)", "Irk / Cins:")
        age, _ = QInputDialog.getText(self, "Hasta Bilgileri (2/2)", "Yaş:")
        weight, _ = QInputDialog.getDouble(self, "Hasta Bilgileri (2/2)", "Kilo (kg):", 4.0, 0.05, 100.0, 2)
        chip, _ = QInputDialog.getText(self, "Hasta Bilgileri (2/2)", "Çip No (Varsa):")

        ok, msg = self.db.register_patient_by_vet(
            self.user["id"], owner_name, owner_email, owner_phone,
            pet_name, species, breed, age, weight, chip
        )
        if ok:
            QMessageBox.information(self, "Kayıt Tamamlandı", msg)
            self.refresh_all_data()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def show_appointment_context_menu(self, pos):
        if self.tbl_tum_randevular.rowCount() == 0:
            return
        menu = QtWidgets.QMenu(self)
        act_approve = menu.addAction("✅ Randevuyu Onayla")
        act_complete = menu.addAction("🏁 Muayene Tamamlandı")
        act_propose = menu.addAction("📅 Reddet ve Yeni Gün/Saat Öner")
        act_cancel = menu.addAction("❌ Doğrudan İptal Et")

        action = menu.exec_(self.tbl_tum_randevular.viewport().mapToGlobal(pos))
        if action == act_approve:
            self.change_appointment_status("Onaylandı")
        elif action == act_complete:
            self.change_appointment_status("Tamamlandı")
        elif action == act_propose:
            self.open_propose_date_dialog()
        elif action == act_cancel:
            self.change_appointment_status("İptal Edildi")

    def reject_or_propose_appointment(self):
        row = self.tbl_tum_randevular.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen tablodan bir randevu seçin.")
            return

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Randevu İşlemi")
        msg_box.setText("Seçili randevu için hangi işlemi yapmak istiyorsunuz?")
        btn_propose = msg_box.addButton("📅 Yeni Gün/Saat Öner", QMessageBox.AcceptRole)
        btn_complete = msg_box.addButton("🏁 Tamamlandı İşaretle", QMessageBox.ActionRole)
        btn_reject = msg_box.addButton("❌ Doğrudan Reddet", QMessageBox.DestructiveRole)
        msg_box.addButton("Vazgeç", QMessageBox.RejectRole)
        msg_box.exec_()

        clicked = msg_box.clickedButton()
        if clicked == btn_propose:
            self.open_propose_date_dialog()
        elif clicked == btn_complete:
            self.change_appointment_status("Tamamlandı")
        elif clicked == btn_reject:
            self.change_appointment_status("Reddedildi")

    def open_propose_date_dialog(self):
        row = self.tbl_tum_randevular.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen tablodan bir randevu seçin.")
            return
        app_id = int(self.tbl_tum_randevular.item(row, 0).text())
        dlg = ProposeDateDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            new_date, new_time, note = dlg.get_values()
            self.db.propose_new_appointment_date(app_id, self.user["id"], new_date, new_time, note)
            QMessageBox.information(
                self, "Öneri İletildi",
                f"Hayvan sahibine {new_date} {new_time} tarihi önerildi ve mesaj gönderildi."
            )
            self.refresh_all_data()

    def show_patient_context_menu(self, pos):
        if self.tbl_tum_hastalar.rowCount() == 0:
            return
        menu = QtWidgets.QMenu(self)
        export_action = menu.addAction("📄 Sağlık Karnesini Dışa Aktar (.csv)")
        delete_action = menu.addAction("🗑️ Seçili Hastayı Sil")
        action = menu.exec_(self.tbl_tum_hastalar.viewport().mapToGlobal(pos))
        if action == export_action:
            self.export_selected_patient_card()
        elif action == delete_action:
            self.delete_selected_patient()

    def export_selected_patient_card(self):
        row = self.tbl_tum_hastalar.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen karnesini dışa aktarmak istediğiniz hastayı seçin.")
            return
        pet_id = int(self.tbl_tum_hastalar.item(row, 0).text())
        pet = next((p for p in self.all_pets if p["id"] == pet_id), None)
        if not pet:
            return

        all_records = self.db.get_medical_records_by_vet(self.user["id"])
        pet_records = [r for r in all_records if r["pet_id"] == pet_id]

        default_name = f"{pet['name']}_Saglik_Karnesi.csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Sağlık Karnesini Kaydet", default_name, "CSV Dosyası (*.csv)"
        )
        if not file_path:
            return

        with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["PetInGO EVCİL HAYVAN SAĞLIK KARNESİ"])
            writer.writerow(["Klinik", self.user.get("clinic_name") or "-", "Veteriner Hekim", self.user["full_name"]])
            writer.writerow(["Hasta Adı", pet["name"], "Tür / Irk", f"{pet['species']} / {pet.get('breed') or '-'}"])
            writer.writerow(["Yaş / Kilo", f"{pet.get('age') or '-'} / {pet.get('weight') or '-'} kg", "Çip No", pet.get("chip_no") or "-"])
            writer.writerow(["Sahibi", pet["owner_name"], "Telefon", pet["owner_phone"]])
            writer.writerow([])
            writer.writerow(["İşlem Tarihi", "İşlem Türü", "Aşı / Tedavi Adı", "Sonraki Kontrol", "İşlem Ücreti (TL)", "Hekim Notu"])
            for r in pet_records:
                writer.writerow([
                    r["record_date"], r["record_type"], r["title"],
                    r.get("next_due_date") or "-", f"{r.get('fee') or 0:.0f}", r.get("notes") or "-"
                ])

        QMessageBox.information(self, "Dışa Aktarıldı", f"Sağlık karnesi başarıyla kaydedildi:\n{file_path}")

    def delete_selected_patient(self):
        row = self.tbl_tum_hastalar.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen silmek istediğiniz hastayı tablodan seçin.")
            return
        pet_id = int(self.tbl_tum_hastalar.item(row, 0).text())
        pet_name = self.tbl_tum_hastalar.item(row, 1).text()

        reply = QMessageBox.question(
            self,
            "Hasta Silme Onayı",
            f"'{pet_name}' adlı hastayı ve tüm randevu/aşı kayıtlarını silmek istediğinize emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.db.delete_pet(pet_id)
            QMessageBox.information(self, "Silindi", f"{pet_name} hasta listesinden silindi.")
            self.refresh_all_data()

    def change_appointment_status(self, new_status):
        row = self.tbl_tum_randevular.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen tablodan bir randevu seçin.")
            return
        app_id = int(self.tbl_tum_randevular.item(row, 0).text())
        self.db.update_appointment_status(app_id, new_status)
        QMessageBox.information(self, "Güncellendi", f"Randevu durumu '{new_status}' olarak işaretlendi.")
        self.refresh_all_data()

    def save_medical_record(self):
        pet_id = self.cmb_asi_hasta.currentData()
        title = self.txt_asi_adi.text().strip()
        next_date = self.date_sonraki_asi.date().toString("yyyy-MM-dd")
        notes = self.txt_muayene_notu.toPlainText().strip()
        fee = self.spin_islem_ucreti.value()

        if not pet_id or not title:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen hasta seçin ve aşı/işlem adını girin.")
            return

        rec_type = "Aşı" if "aşı" in title.lower() else "Muayene"
        self.db.add_medical_record(pet_id, self.user["id"], rec_type, title, next_date, notes, fee=fee)
        QMessageBox.information(self, "Kaydedildi", f"Aşı/Muayene kaydı ({fee:.0f} ₺) başarıyla işlendi.")
        self.txt_asi_adi.clear()
        self.txt_muayene_notu.clear()
        self.spin_islem_ucreti.setValue(0.0)
        self.refresh_all_data()

    def load_chat_history(self, item):
        owner = item.data(32)
        self.selected_owner_id = owner["id"]
        self.lbl_aktif_sohbet_kisi.setText(f"💬 {owner['full_name']} ile Sohbet")
        msgs = self.db.get_conversation(self.user["id"], self.selected_owner_id)
        lines = []
        for m in msgs:
            who = "Siz" if m["sender_id"] == self.user["id"] else m["sender_name"]
            lines.append(f"[{m['sent_at']}] {who}: {m['content']}")
        self.txt_sohbet_gecmisi.setPlainText("\n\n".join(lines))

    def send_chat_message(self):
        if not self.selected_owner_id:
            QMessageBox.warning(self, "Uyarı", "Lütfen sol listeden bir hayvan sahibi seçin.")
            return
        text = self.txt_yeni_mesaj.text().strip()
        if not text:
            return
        self.db.send_message(self.user["id"], self.selected_owner_id, text)
        self.txt_yeni_mesaj.clear()
        current_item = self.list_sohbet_kisiler.currentItem()
        if current_item:
            self.load_chat_history(current_item)

    def update_profile(self):
        ad = self.txt_profil_ad.text().strip()
        klinik = self.txt_profil_klinik.text().strip()
        sicil = self.txt_profil_sicil.text().strip()
        email = self.txt_profil_email.text().strip()
        tel = self.txt_profil_tel.text().strip()
        adres = self.txt_profil_adres.text().strip()

        if not ad or not email or not tel:
            QMessageBox.warning(self, "Eksik Bilgi", "Ad soyad, e-posta ve telefon alanları boş bırakılamaz.")
            return

        ok, msg, updated_user = self.db.update_user_profile(
            self.user["id"], ad, email, tel, adres, clinic_name=klinik, license_no=sicil
        )
        if ok:
            self.user = updated_user
            QMessageBox.information(self, "Güncellendi", msg)
            self.refresh_all_data()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def update_password(self):
        mevcut = self.txt_mevcut_sifre.text()
        yeni = self.txt_yeni_sifre.text()
        tekrar = self.txt_yeni_sifre_tekrar.text()

        if not mevcut or not yeni or not tekrar:
            QMessageBox.warning(self, "Eksik Bilgi", "Tüm şifre alanlarını doldurun.")
            return
        if yeni != tekrar:
            QMessageBox.warning(self, "Uyuşmazlık", "Yeni şifreler eşleşmiyor.")
            return

        ok, msg = self.db.change_user_password(self.user["id"], mevcut, yeni)
        if ok:
            QMessageBox.information(self, "Başarılı", msg)
            self.txt_mevcut_sifre.clear()
            self.txt_yeni_sifre.clear()
            self.txt_yeni_sifre_tekrar.clear()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def logout(self):
        self.close()
        self.login_window.show()
