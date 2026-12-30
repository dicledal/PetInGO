import os
import csv
from PyQt5 import QtWidgets, uic
from PyQt5.QtCore import QDate, QTime, Qt
from PyQt5.QtGui import QPixmap, QKeySequence, QColor
from PyQt5.QtWidgets import QMessageBox, QTableWidgetItem, QFileDialog, QHeaderView

from models import User, Pet, MedicalRecord

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class OwnerDashboardWindow(QtWidgets.QWidget):
    def __init__(self, db, user_data, login_window):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "sahip_sayfa.ui"), self)
        self.db = db
        self.user = user_data
        self.owner_model = User.from_dict(user_data)
        self.login_window = login_window
        self.selected_vet_id = None
        self.linked_vets = []
        self.owner_pets = []
        self.owner_appointments = []

        logo_path = os.path.join(BASE_DIR, "assets", "logo.png")
        if os.path.exists(logo_path):
            self.lbl_logo.setPixmap(QPixmap(logo_path))

        self.date_randevu.setDate(QDate.currentDate().addDays(1))
        self.time_randevu.setTime(QTime(10, 30))

        self.spin_mama_kilo.setMinimum(0.05)
        self.spin_mama_kilo.setDecimals(2)

        self.cmb_pet_tur.clear()
        self.cmb_pet_tur.addItems(["Kedi", "Köpek", "Kuş"])
        self.cmb_mama_tur.clear()
        self.cmb_mama_tur.addItems(["Kedi", "Köpek", "Kuş"])

        self.menu_buttons = [
            self.btn_menu_anasayfa,
            self.btn_menu_hayvanlar,
            self.btn_menu_randevu,
            self.btn_menu_saglik,
            self.btn_menu_mama,
            self.btn_menu_mesajlar,
            self.btn_menu_profil,
        ]
        self.btn_menu_anasayfa.clicked.connect(lambda: self.switch_page(0))
        self.btn_menu_hayvanlar.clicked.connect(lambda: self.switch_page(1))
        self.btn_menu_randevu.clicked.connect(lambda: self.switch_page(2))
        self.btn_menu_saglik.clicked.connect(lambda: self.switch_page(3))
        self.btn_menu_mama.clicked.connect(lambda: self.switch_page(4))
        self.btn_menu_mesajlar.clicked.connect(lambda: self.switch_page(5))
        self.btn_menu_profil.clicked.connect(lambda: self.switch_page(6))
        self.btn_cikis.clicked.connect(self.logout)

        self.btn_hizli_randevu.clicked.connect(lambda: self.switch_page(2))
        self.cmb_aktif_hayvan.currentIndexChanged.connect(self.update_selected_pet_card)
        self.btn_hayvan_ekle.clicked.connect(self.add_pet)
        self.btn_randevu_olustur.clicked.connect(self.create_appointment)
        self.btn_randevu_iptal.clicked.connect(self.cancel_appointment)

        self.tbl_owner_randevular.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl_owner_randevular.customContextMenuRequested.connect(self.show_owner_appointment_menu)

        self.tbl_hayvanlarim.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl_hayvanlarim.customContextMenuRequested.connect(self.show_pet_context_menu)
        QtWidgets.QShortcut(QKeySequence("Delete"), self.tbl_hayvanlarim, self.delete_selected_pet)
        QtWidgets.QShortcut(QKeySequence("Backspace"), self.tbl_hayvanlarim, self.delete_selected_pet)

        self.cmb_mama_hayvan.currentIndexChanged.connect(self.fill_food_calc_from_pet)
        self.btn_mama_hesapla.clicked.connect(self.calculate_daily_food)

        self.list_sohbet_vetler.itemClicked.connect(self.load_chat_history)
        self.btn_mesaj_gonder.clicked.connect(self.send_chat_message)
        self.txt_yeni_mesaj.returnPressed.connect(self.send_chat_message)
        self.btn_profil_kaydet.clicked.connect(self.update_profile)
        self.btn_sifre_degistir.clicked.connect(self.update_password)

        combo_style = """
        QComboBox {
            background-color: #ffffff;
            border: 1.5px solid #dce3ec;
            border-radius: 12px;
            padding: 8px 34px 8px 14px;
            color: #2c3e50;
            font-size: 13px;
            font-weight: bold;
        }
        QComboBox:hover {
            border: 1.5px solid #2e86de;
        }
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 30px;
            border: none;
            background: transparent;
        }
        QComboBox::down-arrow {
            width: 0px;
            height: 0px;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 6px solid #2e86de;
            margin-right: 10px;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            border: 1px solid #dce3ec;
            border-radius: 8px;
            selection-background-color: #ebf5fb;
            selection-color: #2e86de;
            padding: 4px;
            outline: 0px;
        }
        """
        for cmb in [
            self.cmb_aktif_hayvan,
            self.cmb_pet_tur,
            self.cmb_randevu_hayvan,
            self.cmb_randevu_vet,
            self.cmb_mama_hayvan,
            self.cmb_mama_tur,
            self.cmb_mama_yas_donem,
            self.cmb_mama_kisir,
            self.cmb_mama_aktivite,
        ]:
            cmb.setStyleSheet(combo_style)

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
            self.tbl_owner_ozet_randevu,
            self.tbl_hayvanlarim,
            self.tbl_owner_randevular,
            self.tbl_owner_asilar,
            self.tbl_owner_muayeneler,
        ]:
            header = tbl.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setDefaultAlignment(Qt.AlignCenter)
            header.setStyleSheet(header_style)
            tbl.setWordWrap(True)

        self.refresh_all_data()

    def switch_page(self, index):
        self.stackedWidget.setCurrentIndex(index)
        for i, btn in enumerate(self.menu_buttons):
            if i == index:
                btn.setStyleSheet(
                    "background-color: #2e86de; color: #ffffff; border: none; "
                    "border-radius: 10px; padding: 10px 15px; text-align: left; "
                    "font-size: 13px; font-weight: bold;"
                )
            else:
                btn.setStyleSheet(
                    "background-color: transparent; color: #576574; border: none; "
                    "border-radius: 10px; padding: 10px 15px; text-align: left; "
                    "font-size: 13px; font-weight: bold;"
                )
        self.refresh_all_data()

    def refresh_all_data(self):
        self.lbl_sahip_isim.setText(self.user.get("full_name", ""))
        self.lbl_sahip_tel.setText(self.user.get("phone", ""))
        self.lbl_sayfa_baslik.setText(f"Hoş Geldiniz, {self.user.get('full_name', '').split()[0]} 👋")

        self.txt_profil_ad.setText(self.user.get("full_name", ""))
        self.txt_profil_email.setText(self.user.get("email", ""))
        self.txt_profil_tel.setText(self.user.get("phone", ""))
        self.txt_profil_adres.setText(self.user.get("address") or "")

        pets = self.db.get_pets_by_owner(self.user["id"])
        self.owner_pets = pets
        appointments = self.db.get_appointments_by_owner(self.user["id"])
        records = self.db.get_medical_records_by_owner(self.user["id"])

        vets = self.db.get_vets_for_owner(self.user["id"])
        self.linked_vets = vets

        current_pet_id = self.cmb_aktif_hayvan.currentData()
        self.cmb_aktif_hayvan.blockSignals(True)
        self.cmb_aktif_hayvan.clear()
        self.cmb_randevu_hayvan.clear()
        self.cmb_mama_hayvan.clear()
        self.cmb_randevu_hayvan.addItem("Evcil Hayvan Seçiniz...", None)
        self.cmb_mama_hayvan.addItem("Kayıtlı Hayvandan Seç (İsteğe Bağlı)...", None)

        if not pets:
            self.cmb_aktif_hayvan.addItem("🐾 Henüz Hayvan Eklenmedi", None)
        else:
            for p in pets:
                self.cmb_aktif_hayvan.addItem(f"🐾 {p['name']} ({p['species']})", p)
                self.cmb_randevu_hayvan.addItem(f"{p['name']} ({p['species']})", p["id"])
                self.cmb_mama_hayvan.addItem(f"{p['name']} ({p['species']} - {p.get('weight') or 0} kg)", p)
            if current_pet_id:
                for idx in range(self.cmb_aktif_hayvan.count()):
                    data = self.cmb_aktif_hayvan.itemData(idx)
                    if data and data["id"] == current_pet_id["id"]:
                        self.cmb_aktif_hayvan.setCurrentIndex(idx)
                        break
        self.cmb_aktif_hayvan.blockSignals(False)
        self.update_selected_pet_card()

        active_apps = [a for a in appointments if a["status"] in ("Bekliyor", "Onaylandı")]

        urgent_vaccines = []
        for r in records:
            rec_obj = MedicalRecord.from_dict(r)
            days_left = rec_obj.days_until_due()
            if days_left is not None and days_left <= 7:
                urgent_vaccines.append((days_left, r))
        urgent_vaccines.sort(key=lambda x: x[0])

        self.lbl_stat_r_num.setText(str(len(active_apps)))
        self.lbl_stat_a_num.setText(str(len(urgent_vaccines)))

        self.tbl_owner_ozet_randevu.setRowCount(len(appointments))
        for row, a in enumerate(appointments):
            self.tbl_owner_ozet_randevu.setItem(row, 0, QTableWidgetItem(f"{a['app_date']} {a['app_time']}"))
            self.tbl_owner_ozet_randevu.setItem(row, 1, QTableWidgetItem(a["pet_name"]))
            self.tbl_owner_ozet_randevu.setItem(row, 2, QTableWidgetItem(f"{a['vet_name']} ({a.get('clinic_name') or '-'})"))
            self.tbl_owner_ozet_randevu.setItem(row, 3, QTableWidgetItem(a["status"]))

        self.list_owner_asilar.clear()
        if not urgent_vaccines:
            self.list_owner_asilar.addItem("✅ Önümüzdeki 7 gün içinde yaklaşan/gecikmiş aşı yok.")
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
                self.list_owner_asilar.addItem(item)

        self.tbl_hayvanlarim.setRowCount(len(pets))
        for row, p in enumerate(pets):
            self.tbl_hayvanlarim.setItem(row, 0, QTableWidgetItem(p["name"]))
            self.tbl_hayvanlarim.setItem(row, 1, QTableWidgetItem(p["species"]))
            self.tbl_hayvanlarim.setItem(row, 2, QTableWidgetItem(p.get("breed") or "-"))
            self.tbl_hayvanlarim.setItem(row, 3, QTableWidgetItem(p.get("age") or "-"))
            self.tbl_hayvanlarim.setItem(row, 4, QTableWidgetItem(str(p.get("weight") or "-")))
            self.tbl_hayvanlarim.setItem(row, 5, QTableWidgetItem(p.get("chip_no") or "-"))

        self.cmb_randevu_vet.clear()
        self.list_sohbet_vetler.clear()
        if not vets:
            self.cmb_randevu_vet.addItem("Henüz Bir Kliniğe Kayıtlı Değilsiniz", None)
        else:
            self.cmb_randevu_vet.addItem("Veteriner Hekiminizi Seçiniz...", None)
            for v in vets:
                label = f"{v['full_name']} - {v.get('clinic_name') or 'Klinik'}"
                self.cmb_randevu_vet.addItem(label, v["id"])
                item = QtWidgets.QListWidgetItem(f"🩺 {label}")
                item.setData(32, v)
                self.list_sohbet_vetler.addItem(item)

        self.owner_appointments = appointments
        self.tbl_owner_randevular.setRowCount(len(appointments))
        for row, a in enumerate(appointments):
            self.tbl_owner_randevular.setItem(row, 0, QTableWidgetItem(f"{a['app_date']} {a['app_time']}"))
            self.tbl_owner_randevular.setItem(row, 1, QTableWidgetItem(a["pet_name"]))
            self.tbl_owner_randevular.setItem(row, 2, QTableWidgetItem(f"{a['vet_name']} ({a.get('clinic_name') or '-'})"))
            self.tbl_owner_randevular.setItem(row, 3, QTableWidgetItem(a.get("reason") or "-"))
            self.tbl_owner_randevular.setItem(row, 4, QTableWidgetItem(a["status"]))

        asi_list = [r for r in records if r["record_type"] == "Aşı"]
        muayene_list = [r for r in records if r["record_type"] != "Aşı"]

        self.tbl_owner_asilar.setRowCount(len(asi_list))
        for row, r in enumerate(asi_list):
            self.tbl_owner_asilar.setItem(row, 0, QTableWidgetItem(r["pet_name"]))
            self.tbl_owner_asilar.setItem(row, 1, QTableWidgetItem(r["title"]))
            self.tbl_owner_asilar.setItem(row, 2, QTableWidgetItem(r["record_date"]))
            self.tbl_owner_asilar.setItem(row, 3, QTableWidgetItem(r.get("next_due_date") or "-"))
            self.tbl_owner_asilar.setItem(row, 4, QTableWidgetItem(r["vet_name"]))

        self.tbl_owner_muayeneler.setRowCount(len(muayene_list))
        for row, r in enumerate(muayene_list):
            fee_val = r.get("fee") or 0
            note_display = r.get("notes") or "-"
            if fee_val > 0:
                note_display = f"[{fee_val:.0f} ₺] {note_display}"
            self.tbl_owner_muayeneler.setItem(row, 0, QTableWidgetItem(r["record_date"]))
            self.tbl_owner_muayeneler.setItem(row, 1, QTableWidgetItem(r["pet_name"]))
            self.tbl_owner_muayeneler.setItem(row, 2, QTableWidgetItem(f"{r['vet_name']} ({r.get('clinic_name') or '-'})"))
            self.tbl_owner_muayeneler.setItem(row, 3, QTableWidgetItem(r["title"]))
            self.tbl_owner_muayeneler.setItem(row, 4, QTableWidgetItem(note_display))

    def update_selected_pet_card(self):
        vet_info = (
            ", ".join([f"{v['full_name']} ({v.get('clinic_name') or 'Klinik'})" for v in self.linked_vets])
            if self.linked_vets else "Henüz klinik kaydı yapılmadı"
        )
        pet = self.cmb_aktif_hayvan.currentData()
        if not pet:
            self.lbl_pet_kart_ad.setText("🐾 Henüz Evcil Hayvan Eklenmedi")
            self.lbl_pet_kart_detay.setText(f"Sorumlu Veteriner Hekim: {vet_info}")
            return
        self.lbl_pet_kart_ad.setText(f"🐾 {pet['name']}")
        self.lbl_pet_kart_detay.setText(
            f"Tür / Irk: {pet['species']} - {pet.get('breed') or '-'}   |   "
            f"Yaş: {pet.get('age') or '-'}   |   Kilo: {pet.get('weight') or '-'} kg\n"
            f"🩺 Sorumlu Veteriner Hekim: {vet_info}"
        )

    def add_pet(self):
        ad = self.txt_pet_ad.text().strip()
        tur = self.cmb_pet_tur.currentText()
        irk = self.txt_pet_irk.text().strip()
        yas = self.txt_pet_yas.text().strip()
        kilo_str = self.txt_pet_kilo.text().strip().replace(",", ".")
        cip = self.txt_pet_cip.text().strip()

        if not ad:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen evcil hayvanınızın adını girin.")
            return

        try:
            kilo = float(kilo_str) if kilo_str else 0.0
        except ValueError:
            QMessageBox.warning(self, "Hatalı Değer", "Kilo alanına sayısal bir değer girin (Örn: 4.5).")
            return

        self.db.add_pet(self.user["id"], ad, tur, irk, yas, kilo, cip)
        QMessageBox.information(self, "Kaydedildi", f"{ad} başarıyla dostlarınıza eklendi!")
        for f in [self.txt_pet_ad, self.txt_pet_irk, self.txt_pet_yas, self.txt_pet_kilo, self.txt_pet_cip]:
            f.clear()
        self.refresh_all_data()

    def show_pet_context_menu(self, pos):
        if self.tbl_hayvanlarim.rowCount() == 0:
            return
        menu = QtWidgets.QMenu(self)
        export_action = menu.addAction("📄 Sağlık Karnesini Dışa Aktar (.csv)")
        delete_action = menu.addAction("🗑️ Seçili Hayvanı Sil")
        action = menu.exec_(self.tbl_hayvanlarim.viewport().mapToGlobal(pos))
        if action == export_action:
            self.export_selected_pet_card()
        elif action == delete_action:
            self.delete_selected_pet()

    def export_selected_pet_card(self):
        row = self.tbl_hayvanlarim.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen karnesini dışa aktarmak istediğiniz hayvanı seçin.")
            return
        pet = self.owner_pets[row]
        all_records = self.db.get_medical_records_by_owner(self.user["id"])
        pet_records = [r for r in all_records if r["pet_id"] == pet["id"]]

        default_name = f"{pet['name']}_Saglik_Karnesi.csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Sağlık Karnesini Kaydet", default_name, "CSV Dosyası (*.csv)"
        )
        if not file_path:
            return

        with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["PetInGO EVCİL HAYVAN SAĞLIK KARNESİ"])
            writer.writerow(["Sahibi", self.user["full_name"], "Telefon", self.user["phone"]])
            writer.writerow(["Dost Adı", pet["name"], "Tür / Irk", f"{pet['species']} / {pet.get('breed') or '-'}"])
            writer.writerow(["Yaş / Kilo", f"{pet.get('age') or '-'} / {pet.get('weight') or '-'} kg", "Çip No", pet.get("chip_no") or "-"])
            writer.writerow([])
            writer.writerow(["İşlem Tarihi", "İşlem Türü", "Aşı / Tedavi Adı", "Sonraki Kontrol", "Veteriner Hekim", "Ücret (TL)", "Notlar"])
            for r in pet_records:
                writer.writerow([
                    r["record_date"], r["record_type"], r["title"],
                    r.get("next_due_date") or "-", r["vet_name"], f"{r.get('fee') or 0:.0f}", r.get("notes") or "-"
                ])

        QMessageBox.information(self, "Dışa Aktarıldı", f"Sağlık karnesi başarıyla kaydedildi:\n{file_path}")

    def delete_selected_pet(self):
        row = self.tbl_hayvanlarim.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen silmek istediğiniz hayvanı tablodan seçin.")
            return
        pet = self.owner_pets[row]
        reply = QMessageBox.question(
            self,
            "Kayıt Silme Onayı",
            f"'{pet['name']}' adlı dostunuzu ve bağlı tüm randevu/sağlık kayıtlarını silmek istediğinize emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.db.delete_pet(pet["id"])
            QMessageBox.information(self, "Silindi", f"{pet['name']} kaydı silindi.")
            self.refresh_all_data()

    def create_appointment(self):
        if not self.linked_vets:
            QMessageBox.warning(
                self, "Klinik Kaydı Yok",
                "Randevu alabilmek için önce bir veteriner hekimin sizi kliniğine kaydetmesi gerekir."
            )
            return

        pet_id = self.cmb_randevu_hayvan.currentData()
        vet_id = self.cmb_randevu_vet.currentData()
        app_date = self.date_randevu.date().toString("yyyy-MM-dd")
        app_time = self.time_randevu.time().toString("HH:mm")
        reason = self.txt_randevu_sikayet.toPlainText().strip()

        if not pet_id or not vet_id:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen evcil hayvan ve veteriner hekim seçiniz.")
            return

        self.db.create_appointment(self.user["id"], vet_id, pet_id, app_date, app_time, reason)
        QMessageBox.information(self, "Randevu Oluşturuldu", "Randevu talebiniz veteriner hekime iletildi.")
        self.txt_randevu_sikayet.clear()
        self.refresh_all_data()

    def show_owner_appointment_menu(self, pos):
        row = self.tbl_owner_randevular.currentRow()
        if row < 0:
            return
        app = self.owner_appointments[row]
        menu = QtWidgets.QMenu(self)
        act_accept = None
        if app["status"].startswith("Yeni Tarih Önerildi:"):
            act_accept = menu.addAction("✅ Önerilen Yeni Tarihi Kabul Et")
        act_cancel = menu.addAction("❌ Randevuyu İptal Et")

        action = menu.exec_(self.tbl_owner_randevular.viewport().mapToGlobal(pos))
        if act_accept and action == act_accept:
            parts = app["status"].replace("Yeni Tarih Önerildi:", "").strip().split()
            if len(parts) >= 2:
                self.db.accept_proposed_appointment(app["id"], parts[0], parts[1])
                QMessageBox.information(
                    self, "Randevu Onaylandı",
                    f"Yeni randevu tarihiniz ({parts[0]} {parts[1]}) onaylandı!"
                )
                self.refresh_all_data()
        elif action == act_cancel:
            self.cancel_appointment()

    def cancel_appointment(self):
        row = self.tbl_owner_randevular.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen iptal etmek istediğiniz randevuyu seçin.")
            return
        app = self.owner_appointments[row]
        self.db.update_appointment_status(app["id"], "İptal Edildi")
        QMessageBox.information(self, "İptal Edildi", "Seçili randevu iptal edildi.")
        self.refresh_all_data()

    def fill_food_calc_from_pet(self):
        pet = self.cmb_mama_hayvan.currentData()
        if not pet:
            return
        if pet["species"] in ["Kedi", "Köpek", "Kuş"]:
            self.cmb_mama_tur.setCurrentText(pet["species"])
        if pet.get("weight"):
            self.spin_mama_kilo.setValue(float(pet["weight"]))

    def calculate_daily_food(self):
        tur = self.cmb_mama_tur.currentText()
        kilo = self.spin_mama_kilo.value()
        yas_donem = self.cmb_mama_yas_donem.currentText()
        kisir = "Kısırlaştırılmış" in self.cmb_mama_kisir.currentText()
        aktivite = self.cmb_mama_aktivite.currentText()

        pet_obj = Pet(None, self.user["id"], "Dost", tur, weight=kilo)
        daily_grams, daily_water_ml, ogun = pet_obj.calculate_daily_nutrition(yas_donem, kisir, aktivite)

        self.lbl_gram_deger.setText(f"{daily_grams} gr")
        self.lbl_su_deger.setText(f"{daily_water_ml} ml")
        self.lbl_ogun_deger.setText(ogun)

        if tur == "Kuş":
            gram_agirlik = kilo * 1000
            self.lbl_mama_tavsiye.setText(
                f"📌 {gram_agirlik:.0f} gr ({kilo:.2f} kg) ağırlığındaki kuş dostunuz için günlük yaklaşık "
                f"{daily_grams} gr tohum/pelet yem ve en az {daily_water_ml} ml taze içme suyu önerilir. "
                f"Yemlik kabuklarını günlük üfleyip suyunu her gün tazelemeyi unutmayın."
            )
        else:
            self.lbl_mama_tavsiye.setText(
                f"📌 {kilo:.1f} kg ağırlığındaki {yas_donem.split()[0].lower()} {tur.lower()} dostunuz için "
                f"günlük {daily_grams} gr kuru mamayı {ogun.lower()} halinde bölerek verebilir, "
                f"yanında her zaman en az {daily_water_ml} ml taze su bulundurabilirsiniz."
            )

    def load_chat_history(self, item):
        vet = item.data(32)
        self.selected_vet_id = vet["id"]
        self.lbl_aktif_sohbet_vet.setText(f"🩺 {vet['full_name']} ({vet.get('clinic_name') or 'Klinik'})")
        msgs = self.db.get_conversation(self.user["id"], self.selected_vet_id)
        lines = []
        for m in msgs:
            who = "Siz" if m["sender_id"] == self.user["id"] else m["sender_name"]
            lines.append(f"[{m['sent_at']}] {who}: {m['content']}")
        self.txt_sohbet_gecmisi.setPlainText("\n\n".join(lines))

    def send_chat_message(self):
        if not self.selected_vet_id:
            QMessageBox.warning(self, "Uyarı", "Lütfen sol listeden bir veteriner hekim seçin.")
            return
        text = self.txt_yeni_mesaj.text().strip()
        if not text:
            return
        self.db.send_message(self.user["id"], self.selected_vet_id, text)
        self.txt_yeni_mesaj.clear()
        current_item = self.list_sohbet_vetler.currentItem()
        if current_item:
            self.load_chat_history(current_item)

    def update_profile(self):
        ad = self.txt_profil_ad.text().strip()
        email = self.txt_profil_email.text().strip()
        tel = self.txt_profil_tel.text().strip()
        adres = self.txt_profil_adres.text().strip()

        if not ad or not email or not tel:
            QMessageBox.warning(self, "Eksik Bilgi", "Ad soyad, e-posta ve telefon alanları boş bırakılamaz.")
            return

        ok, msg, updated_user = self.db.update_user_profile(
            self.user["id"], ad, email, tel, adres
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
