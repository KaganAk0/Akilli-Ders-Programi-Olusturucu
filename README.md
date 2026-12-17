<div align="center">

# Akıllı Ders Programı Oluşturucu — Smart School Timetable Studio

<p>
  <a href="#english">🇬🇧 English</a> •
  <a href="#türkçe">🇹🇷 Türkçe</a> •
  <a href="#tech-stack">🛠️ Tech Stack / Teknoloji Stack</a> •
  <a href="#styles">🎨 Styles / Stiller</a>
</p>

<p>
  <img src="https://img.shields.io/github/stars/KaganAk0/Akilli-Ders-Programi-Olusturucu?style=for-the-badge&color=ff0080" alt="GitHub Stars" />
  <img src="https://img.shields.io/github/forks/KaganAk0/Akilli-Ders-Programi-Olusturucu?style=for-the-badge&color=00eaff" alt="GitHub Forks" />
  <img src="https://img.shields.io/github/issues/KaganAk0/Akilli-Ders-Programi-Olusturucu?style=for-the-badge&color=ffe600" alt="GitHub Issues" />
  <img src="https://img.shields.io/github/license/KaganAk0/Akilli-Ders-Programi-Olusturucu?style=for-the-badge&color=7CFF00" alt="License" />
</p>

<p>
  <em>An intelligent, Canva-style school timetable generator supporting Primary, Middle (5-8), and High School curricula with multi-strategy optimization, MEB staff scraping, OCR import, and 3 export styles.</em><br/>
  <em>İlkokul, Ortaokul (5-8) ve Lise kademelerine uygun; akıllı yoğunluk dengelemeli, Canva tarzı Tekli & Çoklu modlu, MEB kadro çekme ve OCR destekli ders programı oluşturucu.</em>
</p>

</div>

---

<h2 id="tech-stack">🛠️ Tech Stack / Teknoloji Stack</h2>

<div align="center">

![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6_Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Pardus](https://img.shields.io/badge/Pardus_19--23_/_Debian_12-A81D33?style=for-the-badge&logo=debian&logoColor=white)
![Windows](https://img.shields.io/badge/Windows_7%2B-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![WebAssembly](https://img.shields.io/badge/Web_/_WASM_(gh--pages)-654FF0?style=for-the-badge&logo=webassembly&logoColor=white)

</div>

| Katman / Layer | Teknoloji / Technology | Açıklama / Description |
| :--- | :--- | :--- |
| **Desktop GUI** | **PySide6 (Qt6)** | Tekli (Canva tarzı sürükle-bırak) ve Çoklu (Akıllı Planlayıcı) masaüstü arayüzü |
| **Smart Scheduler** | **Python Multi-Start Engine** | 6 stratejili simülasyon, uğraş puanı dengeleme, boş gün, bağlı seçmeli ve Beden çakışma önleme |
| **Vector Renderer** | **QPainter / A4 Margin Engine** | Tam sayıya yuvarlanmış kenar boşlukları ile 3 farklı taşmasız baskı stili |
| **Export Pipeline** | **QPdfWriter, QImage, OpenPyXL** | Varsayılan A4 PDF, yüksek çözünürlüklü PNG/JPG ve çok sekmeli `.xlsx` dışa aktarımı |
| **Staff & OCR** | **BeautifulSoup4, Tesseract, PyMuPDF** | MEB K12 teşkilat sayfasından kadro çekme ve görsel/PDF'den OCR ile dijitalleştirme |
| **Web / WASM** | **Pyodide / Responsive Web (`gh-pages`)** | Tarayıcı ve mobil cihazlarda kurulum gerektirmeyen birebir web sürümü |

---

<h2 id="english">🇬🇧 English Version</h2>

**Akıllı Ders Programı Oluşturucu** is a cross-platform desktop and web application built for schools in Türkiye (Primary, Middle School 5-8, and High School). It eliminates manual timetable headaches by combining a Canva-style visual editor (**Single Mode**) with an automated multi-class constraint optimizer (**Multi Mode**).

### 💻 System Requirements
- **Linux:** Pardus 19–23 / Debian 12+ (AppImage or Python 3.10+)
- **Windows:** Windows 7 SP1 / 10 / 11 (Executable `.exe` or Python)
- **Web:** Any modern desktop or mobile browser via GitHub Pages (`gh-pages` branch)
- **Optional OCR:** `tesseract-ocr` (with `tur` language pack for Turkish characters)

### ✨ Features
- **Single Mode (Canva-Style Editor):** Click any header, date, principal name, time slot, or lesson cell to edit live; drag-and-drop teachers/lessons directly onto the A4 canvas; adjust integer mm margins.
- **Multi Mode (Smart School Planner):**
  - Bulk class generator (e.g., `8/A` to `8/F`) and Copy/Paste classes with teachers (preserving homeroom teacher).
  - Subject difficulty/effort scores (`1–10`) balanced evenly across days (without extra per-period stacking penalties), plus an optional hard checkbox that strictly prevents the same lesson from appearing 3+ times consecutively.
  - Linked elective grouping (e.g., `SÇEV → FEN`, `SPOR → BED`) to prevent back-to-back same-branch marathons.
  - Teacher unavailable-day constraints and optional PE/Gym overlap avoidance across classes, with a dedicated **PE Overlap Panel** showing exactly which classes' Physical Education lessons collide on the same day/period.
  - Branch-filtered teacher dropdowns with an **Exception (İstisna)** checkbox to pick from the entire staff when needed.
  - Multi-strategy simulation (6 runs) with automatic zero-reset re-planning if any slot fails.
- **MEB K12 Staff Scraper:** Paste a school's `teskilat.php` URL to import the principal and teachers with branch mappings.
- **OCR Schedule Importer:** Convert existing timetable images or PDFs into editable digital schedules.
- **In-App & External Configs:** Save/load profiles inside `configs/` or export/import standalone `.json` files.

### 🚀 Installation & Usage
1. Clone the repository:
   ```bash
   git clone https://github.com/KaganAk0/Akilli-Ders-Programi-Olusturucu.git
   cd Akilli-Ders-Programi-Olusturucu
   ```
2. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   .venv/bin/python main.py
   ```

---

<h2 id="türkçe">🇹🇷 Türkçe Versiyon</h2>

**Akıllı Ders Programı Oluşturucu**, İlkokul, Ortaokul (5, 6, 7, 8. sınıflar) ve Lise kademeleri için geliştirilmiş pratik ve akıllı bir ders programı hazırlama uygulamasıdır. Canva tarzı görsel düzenleyici (**Tekli Mod**) ile çoklu sınıf dağıtım algoritmasını (**Çoklu Mod**) tek çatı altında birleştirir.

### 💻 Sistem Gereksinimleri
- **Linux:** Pardus 19–23 / Debian 12 ve üzeri (AppImage veya Python 3.10+)
- **Windows:** Windows 7 ve üzeri (`.exe` veya Python)
- **Web / Mobil:** Herhangi bir modern telefon veya bilgisayar tarayıcısı (`gh-pages` dalı)
- **İsteğe Bağlı OCR:** `tesseract-ocr` (Türkçe karakterler için `tur` dil paketi önerilir)

### ✨ Özellikler
- **Tekli (Single) Mod — Canva Tarzı Düzenleyici:**
  - Belgedeki T.C., Kaymakamlık, Okul, Sınıf, Sınıf Öğretmeni, Ders Saatleri, Oluşturulma Tarihi, Müdür adı ve `S.No` alt tablosunu tıklayarak canlı düzenleyin.
  - Sol paletten öğretmen/ders sürükleyip hücrelere bırakın.
  - A4 kenar boşluklarını tam sayı (mm) olarak ayarlayın; taşma olmadan çıktı alın.
- **Çoklu (Multi) Mod — Akıllı Planlayıcı:**
  - **Kademe Desteği:** Varsayılan Ortaokul (5-8) derslerinin yanında tek tıkla **İlkokul (1-4)** veya **Lise (9-12)** müfredatı yükleyin.
  - **Toplu Sınıf & Kopyala/Yapıştır:** Örn. `8/A`–`8/F` arası toplu şube açın; sınıfları öğretmenleriyle birlikte (sınıf öğretmeni hariç) kopyalayıp yapıştırın.
  - **Branşa Özel Öğretmen & İstisna Tiki:** Öğretmen seçerken yalnızca ilgili branş listelenir; **İstisna** tiki işaretlendiğinde tüm okul kadrosundan seçim yapılabilir.
  - **Akıllı Dağıtım & Çoklu Simülasyon:** 6 farklı stratejiyle en iyi programı simüle eder; yerleşemeyen ders olursa 0'dan yeniden planlar. Uğraş puanlarını (ek ardışık ceza olmadan) günlere eşit dağıtır, öğretmen boş günlerine uyar, bağlı seçmeli dersleri (`SÇEV → FEN`, `SPOR → BED`) ayırır ve Beden Eğitimi saha çakışmasını önler.
  - **Kesin Ardışık Engel:** "Aynı dersin 3+ kez art arda gelmesini kesin engelle" tiki işaretliyken aynı dersin bir günde 3 veya daha fazla kez üst üste gelmesi garanti olarak engellenir.
  - **Beden Çakışma Paneli:** Hangi sınıfların Beden Eğitimi / Spor derslerinin hangi gün ve saatte kesiştiğini tablo halinde gösterir.
- **MEB Sitesinden Kadro Çekme & OCR:** Okul teşkilat URL'si ile kadroyu otomatik çekin veya mevcut program görsel/PDF'ini OCR ile dijitale aktarın.
- **Uygulama İçi ve Ayrı Dosya Kayıt:** Profilleri uygulama içine (`configs/`) veya ayrı `.json` dosyası olarak kaydedin.

<h2 id="styles">🎨 3 Farklı Baskı Stili / Export Styles</h2>

| Stil / Style | Açıklama / Description | Format |
| :--- | :--- | :--- |
| **1. MEB Klasik** | Resmi MEB ders programı düzeni ve dinamik `S.No` öğretmen/yer/veli görüşme tablosu | PDF (Varsayılan), PNG/JPG, Excel |
| **2. aSc Tarzı (Reklamsız)** | Blok ders birleşimli, yatay A4, alt filigran olmadan taşmasız düzen | PDF, PNG/JPG, Excel |
| **3. Modern Radiuslu** | Yuvarlatılmış kartlar, branş/kategori renkleri ve modern tipografi | PDF, PNG/JPG, Excel |

---

## 📄 License / Lisans
Bu proje [Apache-2.0](LICENSE) lisansı ile lisanslanmıştır.
