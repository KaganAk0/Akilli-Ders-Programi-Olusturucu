<div align="center">

# Akıllı Ders Programı Oluşturucu — Smart School Timetable Studio

<p>
  <a href="#english">🇬🇧 English</a> •
  <a href="#türkçe">🇹🇷 Türkçe</a> •
  <a href="#tech-stack">🛠️ Tech Stack / Teknoloji Stack</a> •
  <a href="#star-history">📈 Star History</a>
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
| **Desktop GUI** | **PySide6 (Qt6)** | Tekli (Canva tarzı sürükle-bırak) ve Çoklu (Akıllı Planlayıcı) masaüstü arayüzü (`src/ui/`) |
| **Smart Scheduler** | **Python Multi-Start Engine** | 6 stratejili simülasyon, uğraş puanı dengeleme, boş gün, bağlı seçmeli, kesin 3+ ardışık engel ve Beden çakışma önleme (`src/scheduler.py`) |
| **Vector Renderer** | **QPainter / A4 Margin Engine** | Tam sayıya yuvarlanmış kenar boşlukları ile 3 farklı taşmasız baskı stili (`src/renderer.py`) |
| **Export Pipeline** | **QPdfWriter, QImage, OpenPyXL** | Varsayılan A4 PDF, yüksek çözünürlüklü PNG/JPG ve çok sekmeli `.xlsx` dışa aktarımı (`src/exporter.py`) |
| **Staff & OCR** | **BeautifulSoup4, Tesseract, PyMuPDF** | MEB K12 teşkilat sayfasından kadro çekme ve görsel/PDF'den OCR ile dijitalleştirme (`src/scraper.py`, `src/ocr_importer.py`) |
| **Web / WASM** | **Pyodide / Responsive Web (`gh-pages`)** | Tarayıcı ve mobil cihazlarda kurulum gerektirmeyen birebir web sürümü (`wasm_engine.py`, `app.js`) |

---

<h2 id="english">🇬🇧 English Version</h2>

**Smart School Timetable Studio** is a cross-platform desktop and web application built for schools in Türkiye (Primary, Middle School 5-8, and High School). It eliminates manual timetable headaches by combining a Canva-style visual editor (**Single Mode**) with an automated multi-class constraint optimizer (**Multi Mode**).

### Features
- **Single Mode (Canva-Style Editor):** Click any header, date, principal name, time slot, or lesson cell to edit live; drag-and-drop teachers/lessons directly onto the A4 canvas; adjust integer mm margins.
- **Multi Mode (Smart School Planner):** Bulk class generator (`8/A` to `8/F`), copy/paste classes with teachers, subject effort scores (`1–10`) balanced across days without extra consecutive stacking penalties, hard checkbox preventing the same lesson 3+ times consecutively, linked electives (`SÇEV → FEN`, `SPOR → BED`), teacher unavailable days, branch-filtered teacher dropdowns with **Exception** checkbox, and 6-strategy simulation with automatic zero-reset re-planning.
- **PE Overlap Panel:** Dedicated panel showing exactly which classes' Physical Education / Sports lessons collide on the same day and period; optional overlap avoidance during scheduling.
- **3 Curriculum Levels:** Built-in Primary (1-4), Middle School (5-8), and High School (9-12) subject sets based on MEB curricula.
- **MEB K12 Staff Scraper:** Paste a school's `teskilat.php` URL to import the principal and teachers with branch mappings.
- **OCR Schedule Importer:** Convert existing timetable images or PDFs into editable digital schedules.
- **3 Export Styles:** MEB Classic (`S.No` staff/room table), ad-free aSc-style block layout, and Modern Rounded Cards.
- **Cross-Platform Output:** Desktop app (AppImage / Windows `.exe`) and a zero-install browser version via GitHub Pages (`gh-pages`), with SHA-256 checksums (`SHA256SUMS`) published for release artifacts.

### Installation
- **Linux:** Pardus 19–23 / Debian 12+ (AppImage or Python 3.10+)
- **Windows:** Windows 7 SP1 / 10 / 11 (`.exe` or Python)
- **Web / Mobile:** Any modern desktop or mobile browser via GitHub Pages
- **Optional OCR:** `tesseract-ocr` with the `tur` language pack

1. Clone the repository:
   ```bash
   git clone https://github.com/KaganAk0/Akilli-Ders-Programi-Olusturucu.git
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

### Usage & Controls
- **Single Mode:** Select a class, click a cell or header to edit, drag teachers/lessons from the left palette onto the canvas, and adjust A4 margins in mm.
- **Multi Mode:** Define school info, staff, subjects, and classes; assign teachers per class; run **Akıllı Algoritma ile Tüm Programları Oluştur**.
- **Strict 3+ Block:** Tick `Aynı dersin 3+ kez art arda gelmesini kesin engelle` to guarantee no lesson appears 3+ times in a row on any day.
- **PE Overlap Panel:** Click `Beden Çakışma Paneli` to inspect which classes' BED/SPOR lessons overlap by day and period.
- **Save / Load:** Save profiles in-app under `configs/` or export/import standalone `.json` files.
- **Export:** Use the toolbar to export PDF, PNG/JPG, or Excel (`.xlsx`).

### 🎨 3 Export Styles
| Style | Description | Formats |
| :--- | :--- | :--- |
| **1. MEB Classic** | Official MEB timetable layout with dynamic `S.No` staff/room/parent interview table | PDF (default), PNG/JPG, Excel |
| **2. aSc Style (Ad-free)** | Block-lesson merged, landscape A4, overflow-safe layout without watermark | PDF, PNG/JPG, Excel |
| **3. Modern Rounded** | Rounded cards, branch/category colors, and modern typography | PDF, PNG/JPG, Excel |

### Roadmap
- [x] PySide6 desktop app with Single & Multi modes
- [x] 6-strategy smart scheduler, strict 3+ consecutive block, PE overlap panel
- [x] MEB staff scraper, OCR importer, 3 export styles
- [x] Browser-based Pyodide WASM version (`gh-pages`)
- [x] Automated AppImage + Windows EXE release workflow (GitHub Actions) with SHA-256 checksums
- [ ] Further mobile touch drag-and-drop improvements
- [ ] Cloud backup / sync across devices

### 🤝 Contributing
Contributions are what make the open-source community an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.
1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

<h2 id="türkçe">🇹🇷 Türkçe Versiyon</h2>

**Akıllı Ders Programı Oluşturucu**, İlkokul, Ortaokul (5, 6, 7, 8. sınıflar) ve Lise kademeleri için geliştirilmiş pratik ve akıllı bir ders programı hazırlama uygulamasıdır. Canva tarzı görsel düzenleyici (**Tekli Mod**) ile çoklu sınıf dağıtım algoritmasını (**Çoklu Mod**) tek çatı altında birleştirir.

### Özellikler
- **Tekli (Single) Mod — Canva Tarzı Düzenleyici:** Belgedeki T.C., Kaymakamlık, Okul, Sınıf, Sınıf Öğretmeni, Ders Saatleri, Oluşturulma Tarihi, Müdür adı ve `S.No` alt tablosunu tıklayarak canlı düzenleyin; sol paletten öğretmen/ders sürükleyip hücrelere bırakın; A4 kenar boşluklarını tam sayı (mm) ayarlayın.
- **Çoklu (Multi) Mod — Akıllı Planlayıcı:** Toplu sınıf oluşturma (`8/A`–`8/F`), öğretmenleriyle sınıf kopyala/yapıştır (sınıf öğretmeni korunur), uğraş puanlarını (ek ardışık ceza olmadan) günlere dengeli dağıtma, **Kesin Ardışık Engel** checkbox'ı, bağlı seçmeli ders grubu (`SÇEV → FEN`, `SPOR → BED`), öğretmen boş günleri, branşa özel öğretmen listesi + **İstisna** tiki ve 6 stratejili çoklu simülasyon.
- **Beden Çakışma Paneli:** Hangi sınıfların Beden Eğitimi / Spor derslerinin hangi gün ve saatte kesiştiğini tablo halinde gösterir; isteğe bağlı olarak dağıtım sırasında çakışma önlenir.
- **3 Kademe Desteği:** MEB müfredatına uygun İlkokul (1-4), Ortaokul (5-8) ve Lise (9-12) ders setleri.
- **MEB Kadro Çekme:** Okulun `teskilat.php` URL'si ile müdür ve öğretmenleri branş eşleştirmeleriyle içe aktarın.
- **OCR ile Program Aktarma:** Mevcut ders programı görsellerini veya PDF'lerini düzenlenebilir dijital programa dönüştürün.
- **3 Farklı Baskı Stili:** MEB Klasik (`S.No` kadro/yer tablosu), reklamsız aSc tarzı blok düzen ve Modern Yuvarlatılmış Kartlar.
- **Çapraz Platform:** Masaüstü uygulaması (AppImage / Windows `.exe`) ve kurulum gerektirmeyen tarayıcı sürümü (`gh-pages`); sürüm dosyaları için SHA-256 doğrulama toplamları (`SHA256SUMS`).

### Kurulum
- **Linux:** Pardus 19–23 / Debian 12 ve üzeri (AppImage veya Python 3.10+)
- **Windows:** Windows 7 SP1 / 10 / 11 (`.exe` veya Python)
- **Web / Mobil:** Herhangi bir modern telefon veya bilgisayar tarayıcısı
- **İsteğe Bağlı OCR:** `tesseract-ocr` (`tur` dil paketi önerilir)

1. Repoyu klonlayın:
   ```bash
   git clone https://github.com/KaganAk0/Akilli-Ders-Programi-Olusturucu.git
   ```
2. Sanal ortam oluşturup bağımlılıkları yükleyin:
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Uygulamayı başlatın:
   ```bash
   .venv/bin/python main.py
   ```

### Kullanım & Kısayollar
- **Tekli Mod:** Sınıf seçin, hücre veya başlığa tıklayarak düzenleyin, sol paletten öğretmen/ders sürükleyip tuvale bırakın, A4 kenar boşluklarını mm olarak ayarlayın.
- **Çoklu Mod:** Okul bilgileri, kadro, dersler ve sınıfları tanımlayın; her sınıfa öğretmen atayın; **Akıllı Algoritma ile Tüm Programları Oluştur** düğmesine basın.
- **Kesin Ardışık Engel:** `Aynı dersin 3+ kez art arda gelmesini kesin engelle` tikini işaretleyin; aynı dersin bir günde 3 veya daha fazla kez üst üste gelmesi garanti olarak engellenir.
- **Beden Çakışma Paneli:** `Beden Çakışma Paneli` düğmesine tıklayarak hangi sınıfların BED/SPOR derslerinin hangi gün ve saatte kesiştiğini görün.
- **Kaydet / Yükle:** Profilleri uygulama içine (`configs/`) veya ayrı `.json` dosyası olarak kaydedin.
- **Dışa Aktar:** Araç çubuğundan PDF, PNG/JPG veya Excel (`.xlsx`) olarak çıktı alın.

### 🎨 3 Farklı Baskı Stili
| Stil | Açıklama | Formatlar |
| :--- | :--- | :--- |
| **1. MEB Klasik** | Resmi MEB ders programı düzeni ve dinamik `S.No` öğretmen/yer/veli görüşme tablosu | PDF (varsayılan), PNG/JPG, Excel |
| **2. aSc Tarzı (Reklamsız)** | Blok ders birleşimli, yatay A4, alt filigran olmadan taşmasız düzen | PDF, PNG/JPG, Excel |
| **3. Modern Radiuslu** | Yuvarlatılmış kartlar, branş/kategori renkleri ve modern tipografi | PDF, PNG/JPG, Excel |

### Yol Haritası (Roadmap)
- [x] PySide6 masaüstü uygulaması (Tekli + Çoklu mod)
- [x] 6 stratejili akıllı dağıtım, kesin 3+ ardışık engel ve Beden çakışma paneli
- [x] MEB kadro çekme, OCR aktarımı ve 3 baskı stili
- [x] Tarayıcıda çalışan Pyodide WASM web sürümü (`gh-pages`)
- [x] GitHub Actions ile otomatik AppImage + Windows EXE derleme/release ve SHA-256 doğrulama toplamları
- [ ] Mobil dokunmatik sürükle-bırak iyileştirmeleri
- [ ] Cihazlar arası bulut yedekleme / senkronizasyon

### 🤝 Nasıl Katkı Sağlanır?
Açık kaynak dünyasını yaşatan şey sizlerin katkılarıdır. İstediğiniz özelliği eklemekte özgürsünüz:
1. Projeyi Forklayın
2. Yeni bir dal (branch) açın (`git checkout -b ozellik/YeniOzellik`)
3. Yaptığınız değişiklikleri commit edin (`git commit -m 'Yeni bir özellik eklendi'`)
4. Dalınızı (branch) pushlayın (`git push origin ozellik/YeniOzellik`)
5. Bir **Pull Request (PR)** oluşturun.

---

<h2 id="star-history">📈 Star History</h2>

<a href="https://www.star-history.com/?repos=KaganAk0%2FAkilli-Ders-Programi-Olusturucu&type=date&legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/image?repos=KaganAk0/Akilli-Ders-Programi-Olusturucu&type=date&theme=dark&legend=top-left" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/image?repos=KaganAk0/Akilli-Ders-Programi-Olusturucu&type=date&legend=top-left" />
    <img alt="Star History Chart" src="https://api.star-history.com/image?repos=KaganAk0/Akilli-Ders-Programi-Olusturucu&type=date&legend=top-left" />
  </picture>
</a>

---

## Destek / Support

Eğer bu projeyi beğendiyseniz sağ üstten `☆ Star` vererek destek olabilirsiniz!  
If you like this project, please consider giving it a `☆ Star` on GitHub to show your support!

<p>
  <a href="https://github.com/KaganAk0/Akilli-Ders-Programi-Olusturucu/stargazers">
    <img src="https://img.shields.io/github/stars/KaganAk0/Akilli-Ders-Programi-Olusturucu?style=social" alt="Star on GitHub" />
  </a>
</p>

---

## 📄 License / Lisans
Bu proje [Apache-2.0](LICENSE) lisansı ile lisanslanmıştır.
