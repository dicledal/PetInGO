# PetInGO

## Kullandığım Teknolojiler
* **Python 3**
* **PyQt5** ve **Qt Designer** (arayüz tasarımları `.ui` dosyalarıyla yapıldı)
* **MongoDB** (`pymongo` ile bağlantı sağlandı)
* **Matplotlib** (hasta tür dağılımı pasta grafiği için)

## Uygulamada Neler Var?
* **Giriş ve Kayıt:** Veteriner hekim ve hayvan sahibi için ayrı giriş ekranları, şifre sıfırlama ve tekrar tekrar şifre girmemek için "Beni Hatırla" seçeneği.
* **Hasta ve Klinik Yönetimi:** Veterinerin kliniğine yeni hasta ve sahip hesabı ekleyebilmesi, arama/filtreleme ve silme.
* **Randevu Sistemi:** Hayvan sahibinin randevu talebi oluşturması; veterinerin onaylaması, tamamlaması, reddetmesi veya mesajla yeni tarih/saat önermesi.
* **Aşı, Muayene ve Ücret Takibi:** Aşı tarihi 7 gün içine giren veya geciken kayıtlar için uyarı listesi ve yapılan işlemlere ücret girebilme.
* **Mama / Yem Hesaplayıcı:** Kedi, köpek ve kuşlar için kiloya göre günlük mama ve su ihtiyacı hesabı.
* **Grafik ve Çıktı:** Ana sayfada Kedi/Köpek/Kuş dağılımını gösteren pasta grafiği ve sağlık karnesini `.csv` olarak dışa aktarma.
* **Mesajlaşma:** Uygulama içinden veteriner ve hayvan sahibinin yazışabilmesi.

## Veritabanı (MongoDB)
Proje ilk başta SQLite ile yapılmıştı, daha sonra hocanın geri bildirimi üzerine **MongoDB**'ye geçirildi. İlk açılışta veritabanı boşsa test edebilmek için örnek veriler otomatik olarak ekleniyor.

Kullanılan koleksiyonlar (`petingo_vt`):
`kullanicilar`, `hayvanlar`, `randevular`, `saglik_kayitlari`, `mesajlar`, `vet_sahip_iliskileri`, `sayaclar`

