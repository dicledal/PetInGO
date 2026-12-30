import os
import hashlib
from datetime import datetime, timedelta
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError


class Database:
    def __init__(self, uri=None, db_name="petingo_vt"):
        self.uri = uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27017/")
        self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]

        # Koleksiyonlar (Türkçe)
        self.users = self.db["kullanicilar"]
        self.relations = self.db["vet_sahip_iliskileri"]
        self.pets = self.db["hayvanlar"]
        self.appointments = self.db["randevular"]
        self.medical_records = self.db["saglik_kayitlari"]
        self.messages = self.db["mesajlar"]
        self.counters = self.db["sayaclar"]

        self.create_indexes()
        self.seed_demo_data()

    def _next_id(self, name: str) -> int:
        doc = self.counters.find_one_and_update(
            {"_id": name},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return int(doc["seq"])

    @staticmethod
    def _clean(doc):
        if not doc:
            return None
        d = dict(doc)
        d.pop("_id", None)
        return d

    def create_indexes(self):
        self.users.create_index("email", unique=True)
        self.users.create_index("id", unique=True)
        self.relations.create_index([("vet_id", 1), ("owner_id", 1)], unique=True)
        self.pets.create_index("id", unique=True)
        self.appointments.create_index("id", unique=True)
        self.medical_records.create_index("id", unique=True)
        self.messages.create_index("id", unique=True)

    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def seed_demo_data(self):
        if self.users.count_documents({}) > 0:
            return

        pwd = self.hash_password("123456")
        today = datetime.now().date()
        today_str = today.strftime("%Y-%m-%d")
        in_3_days = (today + timedelta(days=3)).strftime("%Y-%m-%d")
        overdue_2_days = (today - timedelta(days=2)).strftime("%Y-%m-%d")
        tomorrow = (today + timedelta(days=1)).strftime("%Y-%m-%d")
        now_str = datetime.now().strftime("%d.%m.%Y %H:%M")

        vet_id = self._next_id("kullanicilar")
        self.users.insert_one({
            "id": vet_id,
            "role": "vet",
            "full_name": "Dr. Ahmet Yılmaz",
            "email": "vet@petingo.com",
            "phone": "0555 111 22 33",
            "password": pwd,
            "clinic_name": "Pati Dostu Veteriner Kliniği",
            "license_no": "TR-43-1024",
            "address": "Kütahya Merkez",
            "created_at": now_str,
        })

        owner_id = self._next_id("kullanicilar")
        self.users.insert_one({
            "id": owner_id,
            "role": "owner",
            "full_name": "Dicle Avru Dal",
            "email": "sahip@petingo.com",
            "phone": "0555 444 55 66",
            "password": pwd,
            "clinic_name": None,
            "license_no": None,
            "address": "Kütahya",
            "created_at": now_str,
        })

        self.relations.update_one(
            {"vet_id": vet_id, "owner_id": owner_id},
            {"$setOnInsert": {"vet_id": vet_id, "owner_id": owner_id, "created_at": now_str}},
            upsert=True,
        )

        pet_cat = self._next_id("hayvanlar")
        self.pets.insert_one({
            "id": pet_cat,
            "owner_id": owner_id,
            "name": "Duman",
            "species": "Kedi",
            "breed": "British Shorthair",
            "age": "2",
            "weight": 4.5,
            "chip_no": "900118001234567",
        })

        pet_dog = self._next_id("hayvanlar")
        self.pets.insert_one({
            "id": pet_dog,
            "owner_id": owner_id,
            "name": "Karabaş",
            "species": "Köpek",
            "breed": "Golden Retriever",
            "age": "3",
            "weight": 28.0,
            "chip_no": "900118007654321",
        })

        pet_bird = self._next_id("hayvanlar")
        self.pets.insert_one({
            "id": pet_bird,
            "owner_id": owner_id,
            "name": "Maviş",
            "species": "Kuş",
            "breed": "Muhabbet Kuşu",
            "age": "1",
            "weight": 0.04,
            "chip_no": "-",
        })

        self.appointments.insert_one({
            "id": self._next_id("randevular"),
            "owner_id": owner_id,
            "vet_id": vet_id,
            "pet_id": pet_cat,
            "app_date": tomorrow,
            "app_time": "14:30",
            "reason": "Yıllık karma aşı kontrolü",
            "status": "Bekliyor",
        })

        self.appointments.insert_one({
            "id": self._next_id("randevular"),
            "owner_id": owner_id,
            "vet_id": vet_id,
            "pet_id": pet_dog,
            "app_date": today_str,
            "app_time": "11:00",
            "reason": "Genel sağlık muayenesi",
            "status": "Onaylandı",
        })

        self.medical_records.insert_one({
            "id": self._next_id("saglik_kayitlari"),
            "pet_id": pet_cat,
            "vet_id": vet_id,
            "record_type": "Aşı",
            "title": "Kuduz Aşısı",
            "record_date": today_str,
            "next_due_date": in_3_days,
            "notes": "Sorunsuz uygulandı.",
            "fee": 450.0,
        })

        self.medical_records.insert_one({
            "id": self._next_id("saglik_kayitlari"),
            "pet_id": pet_dog,
            "vet_id": vet_id,
            "record_type": "Aşı",
            "title": "Karma Aşı (2. Doz)",
            "record_date": today_str,
            "next_due_date": overdue_2_days,
            "notes": "Tekrar dozu gecikti.",
            "fee": 550.0,
        })

        self.medical_records.insert_one({
            "id": self._next_id("saglik_kayitlari"),
            "pet_id": pet_bird,
            "vet_id": vet_id,
            "record_type": "Muayene",
            "title": "Tüy ve Gaga Kontrolü",
            "record_date": today_str,
            "next_due_date": None,
            "notes": "Vitamin desteği önerildi.",
            "fee": 250.0,
        })

        self.messages.insert_one({
            "id": self._next_id("mesajlar"),
            "sender_id": owner_id,
            "receiver_id": vet_id,
            "content": "Merhaba hocam, Dumanın kuduz aşısı yaklaşıyor. Yarın 14:30 uygun mudur?",
            "sent_at": now_str,
        })

    # ================= KULLANICI / AUTH İŞLEMLERİ =================
    def register_user(self, role, full_name, email, phone, password, clinic_name=None, license_no=None):
        try:
            self.users.insert_one({
                "id": self._next_id("kullanicilar"),
                "role": role,
                "full_name": full_name.strip(),
                "email": email.strip().lower(),
                "phone": phone.strip(),
                "password": self.hash_password(password),
                "clinic_name": clinic_name,
                "license_no": license_no,
                "address": "",
                "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
            })
            return True, "Kayıt işlemi başarıyla tamamlandı."
        except DuplicateKeyError:
            return False, "Bu e-posta adresi zaten sistemde kayıtlı."

    def login_user(self, role, identifier, password):
        hashed = self.hash_password(password)
        ident = identifier.strip()
        if role == "vet":
            user = self.users.find_one({
                "role": "vet",
                "password": hashed,
                "$or": [{"email": ident.lower()}, {"license_no": ident}],
            })
        else:
            user = self.users.find_one({
                "role": "owner",
                "email": ident.lower(),
                "password": hashed,
            })
        return self._clean(user)

    def reset_password(self, email, phone, new_password):
        user = self.users.find_one({
            "email": email.strip().lower(),
            "phone": phone.strip(),
        })
        if not user:
            return False, "Girilen e-posta ve telefon numarası ile eşleşen hesap bulunamadı."
        self.users.update_one(
            {"id": user["id"]},
            {"$set": {"password": self.hash_password(new_password)}},
        )
        return True, "Şifreniz başarıyla güncellendi. Yeni şifrenizle giriş yapabilirsiniz."

    def update_user_profile(self, user_id, full_name, email, phone, address, clinic_name=None, license_no=None):
        try:
            self.users.update_one(
                {"id": user_id},
                {"$set": {
                    "full_name": full_name.strip(),
                    "email": email.strip().lower(),
                    "phone": phone.strip(),
                    "address": address.strip(),
                    "clinic_name": clinic_name,
                    "license_no": license_no,
                }},
            )
            updated = self.users.find_one({"id": user_id})
            return True, "Profil bilgileriniz güncellendi.", self._clean(updated)
        except DuplicateKeyError:
            return False, "Bu e-posta adresi başka bir kullanıcı tarafından kullanılıyor.", None

    def change_user_password(self, user_id, current_password, new_password):
        user = self.users.find_one({"id": user_id})
        if not user or user["password"] != self.hash_password(current_password):
            return False, "Mevcut şifreniz hatalı."
        self.users.update_one(
            {"id": user_id},
            {"$set": {"password": self.hash_password(new_password)}},
        )
        return True, "Şifreniz başarıyla değiştirildi."

    # ================= VET (A) -> SAHİP (B) KAYIT & EŞLEŞME =================
    def register_patient_by_vet(self, vet_id, owner_name, owner_email, owner_phone,
                                pet_name, species, breed, age, weight, chip_no):
        clean_email = owner_email.strip().lower()
        existing_user = self.users.find_one({"email": clean_email})

        if existing_user:
            if existing_user["role"] != "owner":
                return False, "Bu e-posta adresi bir veteriner hekim hesabına ait."
            owner_id = existing_user["id"]
            is_new_account = False
        else:
            owner_id = self._next_id("kullanicilar")
            self.users.insert_one({
                "id": owner_id,
                "role": "owner",
                "full_name": owner_name.strip(),
                "email": clean_email,
                "phone": owner_phone.strip(),
                "password": self.hash_password("123456"),
                "clinic_name": None,
                "license_no": None,
                "address": "",
                "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
            })
            is_new_account = True

        self.relations.update_one(
            {"vet_id": vet_id, "owner_id": owner_id},
            {"$setOnInsert": {
                "vet_id": vet_id,
                "owner_id": owner_id,
                "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
            }},
            upsert=True,
        )

        self.pets.insert_one({
            "id": self._next_id("hayvanlar"),
            "owner_id": owner_id,
            "name": pet_name.strip(),
            "species": species,
            "breed": breed.strip(),
            "age": age.strip(),
            "weight": weight,
            "chip_no": chip_no.strip(),
        })

        if is_new_account:
            return True, (
                f"{pet_name} ve sahibi {owner_name} kliniğinize kaydedildi.\n"
                f"Sahip hesabı otomatik oluşturuldu (Geçici Şifre: 123456)."
            )
        return True, f"{pet_name}, mevcut hesap ({existing_user['full_name']}) ile eşleştirilerek kliniğinize eklendi."

    def get_vets_for_owner(self, owner_id):
        vet_ids = [r["vet_id"] for r in self.relations.find({"owner_id": owner_id})]
        if not vet_ids:
            return []
        docs = self.users.find({"id": {"$in": vet_ids}, "role": "vet"})
        return [
            {
                "id": d["id"],
                "full_name": d["full_name"],
                "clinic_name": d.get("clinic_name"),
                "phone": d["phone"],
            }
            for d in docs
        ]

    def get_owners_for_vet(self, vet_id):
        owner_ids = [r["owner_id"] for r in self.relations.find({"vet_id": vet_id})]
        if not owner_ids:
            return []
        docs = self.users.find({"id": {"$in": owner_ids}, "role": "owner"})
        return [
            {
                "id": d["id"],
                "full_name": d["full_name"],
                "phone": d["phone"],
                "email": d["email"],
            }
            for d in docs
        ]

    def get_pets_for_vet(self, vet_id):
        owner_ids = [r["owner_id"] for r in self.relations.find({"vet_id": vet_id})]
        if not owner_ids:
            return []
        owner_map = {
            u["id"]: u for u in self.users.find({"id": {"$in": owner_ids}})
        }
        docs = self.pets.find({"owner_id": {"$in": owner_ids}}).sort("id", -1)
        results = []
        for p in docs:
            d = self._clean(p)
            owner = owner_map.get(d["owner_id"], {})
            d["owner_name"] = owner.get("full_name", "-")
            d["owner_phone"] = owner.get("phone", "-")
            d["owner_email"] = owner.get("email", "-")
            results.append(d)
        return results

    # ================= EVCİL HAYVAN İŞLEMLERİ =================
    def add_pet(self, owner_id, name, species, breed, age, weight, chip_no):
        self.pets.insert_one({
            "id": self._next_id("hayvanlar"),
            "owner_id": owner_id,
            "name": name.strip(),
            "species": species,
            "breed": breed.strip(),
            "age": age.strip(),
            "weight": weight,
            "chip_no": chip_no.strip(),
        })

    def get_pets_by_owner(self, owner_id):
        docs = self.pets.find({"owner_id": owner_id}).sort("id", -1)
        return [self._clean(p) for p in docs]

    def delete_pet(self, pet_id):
        self.appointments.delete_many({"pet_id": pet_id})
        self.medical_records.delete_many({"pet_id": pet_id})
        self.pets.delete_one({"id": pet_id})

    # ================= RANDEVU İŞLEMLERİ =================
    def create_appointment(self, owner_id, vet_id, pet_id, app_date, app_time, reason):
        self.appointments.insert_one({
            "id": self._next_id("randevular"),
            "owner_id": owner_id,
            "vet_id": vet_id,
            "pet_id": pet_id,
            "app_date": app_date,
            "app_time": app_time,
            "reason": reason.strip(),
            "status": "Bekliyor",
        })

    def get_appointments_by_owner(self, owner_id):
        docs = self.appointments.find({"owner_id": owner_id}).sort([("app_date", -1), ("app_time", -1)])
        results = []
        for a in docs:
            d = self._clean(a)
            pet = self.pets.find_one({"id": d["pet_id"]}) or {}
            vet = self.users.find_one({"id": d["vet_id"]}) or {}
            d["pet_name"] = pet.get("name", "-")
            d["vet_name"] = vet.get("full_name", "-")
            d["clinic_name"] = vet.get("clinic_name")
            results.append(d)
        return results

    def get_appointments_by_vet(self, vet_id):
        docs = self.appointments.find({"vet_id": vet_id}).sort([("app_date", -1), ("app_time", 1)])
        results = []
        for a in docs:
            d = self._clean(a)
            pet = self.pets.find_one({"id": d["pet_id"]}) or {}
            owner = self.users.find_one({"id": d["owner_id"]}) or {}
            d["pet_name"] = pet.get("name", "-")
            d["pet_species"] = pet.get("species", "-")
            d["owner_name"] = owner.get("full_name", "-")
            results.append(d)
        return results

    def update_appointment_status(self, appointment_id, status):
        self.appointments.update_one(
            {"id": appointment_id},
            {"$set": {"status": status}},
        )

    def propose_new_appointment_date(self, appointment_id, vet_id, new_date, new_time, note):
        app = self.appointments.find_one({"id": appointment_id})
        if not app:
            return

        status_text = f"Yeni Tarih Önerildi: {new_date} {new_time}"
        if note.strip():
            status_text += f" ({note.strip()})"

        old_reason = app.get("reason") or ""
        new_reason = f"{old_reason} | Öneri: {new_date} {new_time}"

        self.appointments.update_one(
            {"id": appointment_id},
            {"$set": {"status": status_text, "reason": new_reason}},
        )

        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        msg_text = (
            f"📅 Randevu Talebiniz Hakkında: Seçtiğiniz saat uygun olmadığı için "
            f"{new_date} saat {new_time} tarihi önerilmiştir."
        )
        if note.strip():
            msg_text += f" Not: {note.strip()}"

        self.messages.insert_one({
            "id": self._next_id("mesajlar"),
            "sender_id": vet_id,
            "receiver_id": app["owner_id"],
            "content": msg_text,
            "sent_at": now,
        })

    def accept_proposed_appointment(self, appointment_id, new_date, new_time):
        self.appointments.update_one(
            {"id": appointment_id},
            {"$set": {"app_date": new_date, "app_time": new_time, "status": "Onaylandı"}},
        )

    # ================= AŞI & MUAYENE KAYITLARI =================
    def add_medical_record(self, pet_id, vet_id, record_type, title, next_due_date, notes, fee=0.0):
        today = datetime.now().strftime("%Y-%m-%d")
        self.medical_records.insert_one({
            "id": self._next_id("saglik_kayitlari"),
            "pet_id": pet_id,
            "vet_id": vet_id,
            "record_type": record_type,
            "title": title.strip(),
            "record_date": today,
            "next_due_date": next_due_date,
            "notes": notes.strip(),
            "fee": float(fee),
        })

    def get_medical_records_by_vet(self, vet_id):
        docs = self.medical_records.find({"vet_id": vet_id}).sort("id", -1)
        results = []
        for m in docs:
            d = self._clean(m)
            pet = self.pets.find_one({"id": d["pet_id"]}) or {}
            d["pet_name"] = pet.get("name", "-")
            results.append(d)
        return results

    def get_medical_records_by_owner(self, owner_id):
        pet_map = {p["id"]: p for p in self.pets.find({"owner_id": owner_id})}
        if not pet_map:
            return []
        docs = self.medical_records.find({"pet_id": {"$in": list(pet_map.keys())}}).sort("id", -1)
        results = []
        for m in docs:
            d = self._clean(m)
            pet = pet_map.get(d["pet_id"], {})
            vet = self.users.find_one({"id": d["vet_id"]}) or {}
            d["pet_name"] = pet.get("name", "-")
            d["vet_name"] = vet.get("full_name", "-")
            d["clinic_name"] = vet.get("clinic_name")
            results.append(d)
        return results

    # ================= MESAJLAŞMA İŞLEMLERİ =================
    def send_message(self, sender_id, receiver_id, content):
        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        self.messages.insert_one({
            "id": self._next_id("mesajlar"),
            "sender_id": sender_id,
            "receiver_id": receiver_id,
            "content": content.strip(),
            "sent_at": now,
        })

    def get_conversation(self, user1_id, user2_id):
        docs = self.messages.find({
            "$or": [
                {"sender_id": user1_id, "receiver_id": user2_id},
                {"sender_id": user2_id, "receiver_id": user1_id},
            ]
        }).sort("id", 1)
        results = []
        for m in docs:
            d = self._clean(m)
            sender = self.users.find_one({"id": d["sender_id"]}) or {}
            d["sender_name"] = sender.get("full_name", "-")
            results.append(d)
        return results

    def get_recent_messages_for_vet(self, vet_id):
        docs = self.messages.find({"receiver_id": vet_id}).sort("id", -1).limit(10)
        results = []
        for m in docs:
            d = self._clean(m)
            sender = self.users.find_one({"id": d["sender_id"]}) or {}
            d["sender_name"] = sender.get("full_name", "-")
            results.append(d)
        return results
