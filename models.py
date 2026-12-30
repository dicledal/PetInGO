from datetime import datetime


class User:
    def __init__(self, user_id, role, full_name, email, phone, clinic_name=None, license_no=None, address=None):
        self.id = user_id
        self.role = role
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.clinic_name = clinic_name
        self.license_no = license_no
        self.address = address

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            user_id=data.get("id"),
            role=data.get("role"),
            full_name=data.get("full_name", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            clinic_name=data.get("clinic_name"),
            license_no=data.get("license_no"),
            address=data.get("address"),
        )

    def is_vet(self) -> bool:
        return self.role == "vet"


class Pet:
    def __init__(self, pet_id, owner_id, name, species, breed="", age="", weight=0.0, chip_no=""):
        self.id = pet_id
        self.owner_id = owner_id
        self.name = name
        self.species = species
        self.breed = breed
        self.age = age
        self.weight = float(weight) if weight else 0.0
        self.chip_no = chip_no

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            pet_id=data.get("id"),
            owner_id=data.get("owner_id"),
            name=data.get("name", ""),
            species=data.get("species", "Kedi"),
            breed=data.get("breed") or "",
            age=data.get("age") or "",
            weight=data.get("weight") or 0.0,
            chip_no=data.get("chip_no") or "",
        )

    def calculate_daily_nutrition(self, life_stage="Yetişkin", is_neutered=True, activity="Orta"):
        if self.species == "Kuş":
            gram_weight = self.weight * 1000
            ratio = 0.14 if "Yavru" in life_stage else 0.12
            if "Yüksek" in activity:
                ratio += 0.02
            elif "Düşük" in activity:
                ratio -= 0.01
            food_gr = max(3, round(gram_weight * ratio))
            water_ml = max(5, round(gram_weight * 0.18))
            return food_gr, water_ml, "Sürekli Taze Yemlik"

        rer = 70 * (self.weight ** 0.75)
        if "Yavru" in life_stage:
            factor = 2.5 if self.species == "Kedi" else 2.2
            meals = "3 - 4 Öğün"
        elif "Yaşlı" in life_stage:
            factor = 1.1
            meals = "2 Öğün"
        else:
            factor = 1.2 if is_neutered else 1.5
            meals = "2 Öğün"

        if "Yüksek" in activity:
            factor += 0.25
        elif "Düşük" in activity:
            factor -= 0.1

        daily_kcal = rer * factor
        food_gr = round(daily_kcal / 3.7)
        water_ml = round(self.weight * 55)
        return food_gr, water_ml, meals


class MedicalRecord:
    def __init__(self, record_id, pet_id, vet_id, record_type, title, record_date, next_due_date=None, notes="", fee=0.0):
        self.id = record_id
        self.pet_id = pet_id
        self.vet_id = vet_id
        self.record_type = record_type
        self.title = title
        self.record_date = record_date
        self.next_due_date = next_due_date
        self.notes = notes
        self.fee = float(fee) if fee else 0.0

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            record_id=data.get("id"),
            pet_id=data.get("pet_id"),
            vet_id=data.get("vet_id"),
            record_type=data.get("record_type", "Muayene"),
            title=data.get("title", ""),
            record_date=data.get("record_date", ""),
            next_due_date=data.get("next_due_date"),
            notes=data.get("notes") or "",
            fee=data.get("fee") or 0.0,
        )

    def days_until_due(self):
        if not self.next_due_date:
            return None
        try:
            due_dt = datetime.strptime(self.next_due_date, "%Y-%m-%d").date()
            return (due_dt - datetime.now().date()).days
        except ValueError:
            return None
