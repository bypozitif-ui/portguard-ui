# PortGuard UI

Kurulumsuz, modern ve hafif grafik arayüzlü (GUI) Windows port ve arka plan süreç yöneticisi. Hangi uygulamanın hangi portu dinlediğini veya dış ağa bağlandığını tek ekranda görün, port çakışmalarını tek tıkla çözün.

## Öne Çıkan Özellikler
- **Kurulum Gerektirmez (Portable):** Tek çalıştırılabilir `.exe` dosyası olarak çalışır.
- **Anlık Port ve Süreç Analizi:** `LISTENING` (dinlenen) ve `ESTABLISHED` (aktif) bağlantıları, uygulama adını, PID değerini, RAM kullanımını ve dosya yolunu listeler.
- **Akıllı Arama ve Filtreleme:** Port numarasına, `.exe` adına veya PID'ye göre gecikmesiz filtreleme.
- **Hızlı Müdahale:** Portu tutan süreci güvenli onay ile sonlandırma (`Kill`), uygulamanın bulunduğu klasörü açma ve listeyi CSV olarak dışa aktarma.

## Kullanım
[Releases](../../releases) sayfasından `portguard-ui.exe` dosyasını indirip doğrudan çalıştırın.

### Kaynak Koddan Çalıştırma
```bash
pip install -r requirements.txt
python src/main.py
```

---
*Developed by **[İnci Bilgi Teknolojileri](https://incibt.com)** — Kurumsal BT, Donanım ve Yazılım Çözümleri.*
