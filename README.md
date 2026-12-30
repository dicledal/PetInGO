# PetInGO

Bu proje, Kütahya Dumlupınar Üniversitesi Yazılım Mühendisliği Görsel Programlama dersi için geliştirdiğim bir veteriner klinik ve evcil hayvan sağlık takip masaüstü uygulamasıdır.

Veteriner hekimler ile evcil hayvan sahiplerinin randevu, aşı takibi, muayene notları ve mesajlaşma gibi işlerini tek bir yerden kolayca halledebilmesi için tasarladım.

## Kullandığım Teknolojiler
* **Python 3**
* **PyQt5** ve **Qt Designer** (arayüzler `.ui` dosyalarıyla hazırlandı)
* **MongoDB** (`pymongo` ile bağlantı kuruldu)
* **Matplotlib** (hasta tür dağılımı grafiği için)

## Özellikler
* **Giriş ve Kayıt:** Veteriner hekim ve hayvan sahibi için ayrı giriş ekranları, şifre sıfırlama ve "Beni Hatırla" seçeneği.
* **Hasta ve Klinik Yönetimi:** Veterinerin kliniğe yeni hasta ve sahip hesabı ekleyebilmesi, arama/filtreleme ve silme.
* **Randevu Sistemi:** Randevu talebi oluşturma; veterinerin onaylaması, tamamlaması, reddetmesi veya mesajla yeni tarih/saat önermesi.
* **Aşı, Muayene ve Ücret Takibi:** Aşı tarihi 7 gün içine giren veya geciken kayıtlar için uyarı listesi ve yapılan işlemlere ücret (`₺`) girebilme.
* **Mama / Yem Hesaplayıcı:** Kedi, köpek ve kuşlar için kiloya göre günlük mama ve su ihtiyacı hesabı.
* **Grafik ve Çıktı:** Ana sayfada tür dağılımını gösteren pasta grafiği ve sağlık karnesini `.csv` olarak dışa aktarma.
* **Mesajlaşma:** Uygulama içinden veteriner ve hayvan sahibinin yazışabilmesi.

## Veritabanı (MongoDB)
Veriler **MongoDB** üzerinde tutuluyor. Proje ilk açıldığında veritabanı boşsa test edebilmek için örnek veriler otomatik olarak ekleniyor.

Kullanılan koleksiyonlar (`petingo_vt`): `kullanicilar`, `hayvanlar`, `randevular`, `saglik_kayitlari`, `mesajlar`, `vet_sahip_iliskileri`, `sayaclar`

