# Araştırma Raporu: Fiyat Karşılaştırma / En İyi Fırsat Bulucu Yapısı

> Amaç: Kullanıcıya, Cimri.com ve Akakçe.com gibi fiyat kıyas sitelerinden en iyi fırsatları bulup gösteren bir yapı
> kurmak için gereken pazar, hukuk ve teknik araştırmayı toparlamak.

## 1. Rakip / İş Modeli Analizi

Cimri ve Akakçe **satıcı değil, aracı**dır: ürünü stoklamaz, kargolamaz; sadece fiyat/ürün verisini toplar,
karşılaştırır ve kullanıcıyı asıl satıcının sitesine yönlendirir.

- **Veri toplama**: Anlaşmalı oldukları e-ticaret siteleri (Hepsiburada, Trendyol, N11, GittiGidiyor, vb.) ile
  affiliate/partner anlaşması yaparak bu sitelerin ürün/fiyat/stok verisini API veya feed (XML/CSV) üzerinden çekerler.
- **Gelir modeli**: **CPC (tıklama başına) veya CPA (satış başına) komisyon**. Kullanıcı "Satın Al" linkine tıkladığında
  özel bir izleme kodu (tracking parametresi) linke eklenir; bu kod sepete kadar taşınır, sipariş tamamlanırsa
  komisyon tahakkuk eder. Akakçe bazı kategorilerde kendi üzerinden de satın alma akışı sunar.
- **Sonuç**: Bu modelin temel önkoşulu **satıcılarla ticari/API ilişkisi** kurmaktır — rastgele scraping ile
  sürdürülebilir bir iş kurmak zordur, çünkü (a) veri kalitesi/güncelliği garanti edilemez, (b) yasal risk taşır,
  (c) gelir modeli (komisyon) için zaten satıcı ile anlaşma şart.

Kaynaklar: Ticimax blog, Donanım Arşivi forumu, R10.net, Herm.io.

## 2. Veri Kaynağı Stratejisi

Üç seçenek var, önerilen sıra:

### 2.1 Affiliate ağları üzerinden feed (önerilen başlangıç)
Türkiye'de faaliyet gösteren **Awin** ve **Admitad** gibi affiliate ağları, üye oldukları mağazaların ürün
feed'lerini (id, başlık, açıklama, marka, fiyat, kargo, stok, kategori, deeplink, görsel, EAN gibi alanlarla)
XML/CSV veya API olarak sağlar. Bu, hem **yasal hem de gelir modeliyle uyumlu** (tıklama/satış başına komisyon) bir
yoldur ve Cimri/Akakçe'nin kullandığı yönteme en yakın olanıdır.

- Artı: Yasal, güncel, komisyon geliri built-in.
- Eksi: Onay süreci gerekir, her ağın kapsadığı mağaza seti sınırlı, feed formatları ağdan ağa farklı → normalize
  edilmesi gerekir.

### 2.2 Doğrudan mağaza/pazaryeri API'leri
Trendyol, Hepsiburada, N11 gibi pazaryerlerinin **açık API'leri** vardır ama bunlar öncelikle **satıcı
(mağaza sahibi) entegrasyonu** içindir (ürün yükleme, stok/fiyat güncelleme, sipariş çekme) — dışarıdan "tüm
sitedeki tüm ürünlerin fiyatını okuma" amaçlı genel bir public API değildir. Ayrıca Trendyol'un **influencer/affiliate
programı** var; bu da ürün paylaşıp link üzerinden komisyon kazanma amaçlıdır, toplu veri çekme için tasarlanmamıştır.
Sonuç: Bu API'ler *satıcı olarak* veya *tekil ürün linki paylaşan influencer olarak* kullanılabilir, ama bir
karşılaştırma motoru için toplu/otomatik fiyat verisi kaynağı olarak resmi ve ücretsiz biçimde açık değildir.

### 2.3 Web scraping (son çare, dikkatli kullanılmalı)
Teknik olarak mümkün ama:
- **Hukuki risk**: Türk hukukunda scraping'e özgü doğrudan bir yasa yok; ancak (a) **Fikir ve Sanat Eserleri Kanunu**
  kapsamında veri tabanı/site içeriği koruması, (b) **Türk Ticaret Kanunu'ndaki haksız rekabet hükümleri**
  (bir işletmenin derlediği veriyi izinsiz ticari kullanmak) üzerinden değerlendirilebilir. Ayrıca hedef sitenin
  **Kullanım Şartları (ToS)** açıkça scraping'i yasaklıyorsa, sözleşmesel ihlal riski oluşur.
  - Uygulama önerisi: Yalnızca **herkese açık, kişisel veri içermeyen** fiyat/ürün bilgisini, sunucuya aşırı yük
    bindirmeden (rate limiting, robots.txt'e saygı), ticari olmayan/araştırma amaçlı ölçekte ve mümkünse ilgili
    sitenin ToS'unu ihlal etmeden toplamak. Ölçek büyüdükçe mutlaka hukuki danışmanlık alınmalı.
- **Operasyonel risk**: Anti-bot önlemleri (Cloudflare, rate limit, IP engelleme), HTML yapısı değiştikçe kırılan
  scraper'lar, yüksek bakım maliyeti.

**Öneri**: MVP'de scraping'e bel bağlamayın; affiliate ağı feed'leri + (varsa) resmi API'lerle başlayın, scraping'i
sadece feed kapsamayan kaynaklar için ve düşük hacimli/dikkatli biçimde ikinci sırada değerlendirin.

## 3. Ürün Eşleştirme (Product Matching) ve Tekilleştirme

Farklı sitelerdeki "aynı ürünü" tek bir kartta birleştirmek karşılaştırma motorlarının en kritik teknik problemidir.
Endüstride 4 katmanlı bir yaklaşım kullanılıyor:

1. **Kimlik tabanlı eşleştirme (en güvenilir)**: GTIN/EAN/UPC/MPN barkod numarası her iki kaynakta da varsa doğrudan
   eşleştir. Elektronik, kitap, kozmetik gibi barkodlu kategorilerde çok başarılı; moda/kendi markalı ürünlerde barkod
   genelde yok veya satıcıya özel.
2. **Bulanık metin eşleştirme**: Başlık/marka/model için Levenshtein, Jaro-Winkler, n-gram, TF-IDF kosinüs benzerliği
   gibi yöntemlerle "muhtemel aynı ürün" adayları çıkarılır.
3. **Öznitelik (attribute) eşleştirme**: Yapılandırılmış özellikler (renk, beden, kapasite, model yılı) tutarlıysa
   ek doğrulama sinyali olarak kullanılır.
4. **AI/ML ensemble**: Barkod yoksa metin + görsel benzerlik (embedding tabanlı) + öznitelik sinyallerini ağırlıklı
   birleştiren bir model son karar verir; düşük güvenli eşleşmeler insan onayına (moderasyon kuyruğu) düşer.

**MVP önerisi**: Önce sadece GTIN/EAN eşleşmesi olan kategorilerle (elektronik, küçük ev aletleri) başlayın —
karmaşık ML gerektirmez, doğruluk yüksektir, hızlı değer üretir. Bulanık/AI eşleştirme ikinci fazda eklenir.

## 4. "En İyi Fırsat" Skorlama Mantığı

Keepa/CamelCamelCamel modelinden esinlenerek (Amazon fiyat geçmişi takip araçları) önerilen yaklaşım:

- Her ürün-satıcı kombinasyonu için **zaman serisi fiyat geçmişi** tutulur (günlük/periyodik snapshot).
- "İndirim" etiketi sadece anlık fiyat düşüşüne değil, **ürünün kendi geçmişine göre** değerlendirilir: örn. "son
  90 günün en düşük fiyatı", "ortalama fiyatın %X altında" gibi sahte/yapay indirimleri (fiyatı önce yükselt sonce
  "indirimli" göster) filtreler.
- Fırsat skoru için basit ama etkili bir formül: `skor = (referans_fiyat - güncel_fiyat) / referans_fiyat`, burada
  `referans_fiyat` = son N günün medyan/ortalama fiyatı (anlık "liste fiyatı" değil). Buna satıcı güvenilirliği,
  stok durumu, kargo maliyeti gibi ikincil sinyaller de eklenebilir.
- Kullanıcıya **fiyat düşüş bildirimi** (hedef fiyat altına inince e-posta/push) sunmak, elde tutma (retention) için
  en güçlü özelliktir (CamelCamelCamel'in temel özelliği budur).

## 5. Önerilen Teknik Mimari

```
[Kaynaklar]                [Toplama]              [İşleme]                    [Sunum]
Affiliate feed'leri   →    Feed importer     →     Normalize + eşleştirme →    Arama/Filtre API
(Awin, Admitad, ...)       (zamanlanmış job)        (GTIN eşleşme, fuzzy)       Ürün detay + fiyat
Resmi API'ler (varsa) →    API connector     →      Fiyat geçmişi DB    →      geçmişi grafiği
Scraping (dikkatli)   →    Scraper worker    →      Fırsat skorlama     →      Bildirim servisi
                                                     (deal score)                (e-posta/push)
```

- **Veri toplama**: Kaynak başına ayrı, zamanlanmış worker'lar (cron/queue tabanlı); her kaynağın feed/API şeması
  ayrı bir "adapter" ile ortak bir iç veri modeline (`ProductOffer`) dönüştürülür.
- **Depolama**: Ürün kataloğu + tekilleştirilmiş `Product` tablosu, her satıcı için `Offer` (fiyat, stok, link),
  zaman serisi için `PriceHistory` (append-only, ürün+satıcı+timestamp).
- **Eşleştirme motoru**: Batch/async job; GTIN varsa deterministik eşleştirme, yoksa bulanık eşleştirme kuyruğu.
- **Fırsat/sıralama servisi**: Periyodik olarak skorları yeniden hesaplayan bir job + sorgu zamanında sıralama.
- **Bildirim servisi**: Kullanıcı başına hedef fiyat/ürün takibi, eşik aşıldığında tetiklenen event-driven bildirim.
- **API + Frontend**: Arama, filtre (fiyat aralığı, marka, mağaza), ürün detay + fiyat grafiği, "bugünün fırsatları"
  listesi.

## 6. Önerilen Teknoloji Yığını (öneri, zorunlu değil)

| Katman | Öneri | Not |
|---|---|---|
| Backend / API | Node.js (NestJS) veya Python (FastAPI) | Ekibin aşinalığına göre seçilebilir |
| Veri toplama job'ları | Python (requests/httpx, Playwright sadece scraping gerekirse) | Feed parsing için Python'ın veri işleme ekosistemi güçlü |
| Kuyruk / zamanlama | Redis + BullMQ/Celery, veya basit cron | Ölçek büyüdükçe kuyruk gerekir |
| Veritabanı | PostgreSQL (ürün/offer/kullanıcı) + zaman serisi için TimescaleDB uzantısı ya da ayrı bir time-series DB | Fiyat geçmişi hacmi hızlı büyür |
| Arama | PostgreSQL full-text (MVP) → Meilisearch/Elasticsearch (ölçek) | MVP'de aşırı mühendislikten kaçının |
| Bulanık eşleştirme | rapidfuzz (Python) / embedding tabanlı benzerlik (opsiyonel, faz 2) | |
| Bildirim | E-posta (transactional) + web push | |
| Frontend | Next.js/React | SEO açısından SSR önemli (fırsat/kupon siteleri organik trafikten besleniyor) |

## 7. Riskler ve Açık Sorular

1. **Affiliate onayı**: Awin/Admitad gibi ağlara kabul süreci zaman alabilir; küçük/yeni sitelere onay garanti değil.
   → Alternatif/yedek plan: az sayıda mağaza ile manuel/API bazlı pilot başlatmak.
   Bu araştırma web araması sonucu genel bilgiye dayanıyor; Türkiye özelinde hangi ağların hangi mağazaları
   kapsadığı ve onay koşulları başvuru sırasında netleşecektir — kesin veri değildir, doğrulanmalıdır.
2. **Veri tazeliği**: Feed'ler genelde günlük/saatlik güncellenir; anlık stok/fiyat garantisi verilemez → kullanıcıya
   "fiyat son X saatte doğrulandı" gibi şeffaflık gösterilmeli.
3. **Hukuki gri alan (scraping)**: Yukarıda belirtildiği gibi kesin bir yasal netlik yok; ölçek büyüdükçe hukuki
   danışmanlık şart. Bu rapor hukuki tavsiye değildir.
4. **Rekabet**: Cimri/Akakçe/Epey gibi yerleşik oyuncularla doğrudan rekabet zor; niş bir kategori (örn. teknoloji
   ürünleri, belirli bir fiyat aralığı) veya farklılaşan özellik (daha iyi fiyat geçmişi/alarm deneyimi) ile
   başlamak daha gerçekçi.

## Kaynaklar

- [Fiyat Karşılaştırma Sitesi Nedir? – Ticimax](https://www.ticimax.com/blog/fiyat-karsilastirma-sitesi)
- [Akakçe ve Cimri için Fiyat Takip API'si – Donanım Arşivi Forum](https://forum.donanimarsivi.com/konu/akakce-ve-cimri-icin-gelistirdigim-fiyat-takip-apisi.1204506/)
- [Fiyat Karşılaştırma Sitelerinin Sistemi ve Kazanç Modeli – R10.net](https://www.r10.net/sorum-var/2733621-fiyat-karsilastirma-sitelerinin-sistemi-ve-kazanc-modeli-nedir.html)
- [Fiyat Karşılaştırma: Akakçe, Cimri ve Epey Rehberi – Herm.io](https://www.herm.io/tr/alisveris-onerileri/turkiyede-online-alisveriste-fiyat-karsilastirma-rehberi-akakce-cimri-epey-ve-pratik-fiyat-takibi/)
- [AI Product Matching – Pricefy](https://www.pricefy.io/features/products-automatch)
- [How Product Matching Works in Price Monitoring – TGN Data](https://tgndata.com/how-product-matching-works-in-price-monitoring)
- [Product Matching for Price Monitoring 2026 – Scrapewise](https://scrapewise.ai/blogs/product-matching-price-monitoring-2026)
- [Web Kazıma ve Türk Hukukundaki Yasal Durum – LinkedIn](https://tr.linkedin.com/pulse/web-kazima-scraping-ve-turk-hukukundaki-yasal-durum-y%C4%B1lmaz-rvpcf)
- [Web Scraping Eyleminin Haksız Rekabet Açısından Değerlendirilmesi – Göksu Safi Işık](https://www.goksusafiisik.av.tr/tr/publications/2025-summer-issue/web-scraping-eyleminin-haksiz-rekabet-acisindan-degerlendirilmesi?id=510)
- [E-Ticaret İçin KVKK Rehberi – useinbox](https://useinbox.com/blog/e-ticaret-icin-kvkk-rehberi-yasal-zorunluluklar-veri-guvenligi-ve-uyum-sureci/)
- [Trendyol Developers – Entegrasyon Dokümantasyonu](https://developers.trendyol.com/)
- [Trendyol Affiliate Programı](https://www.trendyol.com/s/trendyol-affiliate-programi)
- [Admitad Turkey Affiliate Programs](https://www.admitad.com/store/turkey/)
- [Awin Product Feed Optimization Guide – WISEPIM](https://wisepim.com/guides/product-feed-optimization/awin)
- [CamelCamelCamel vs Keepa – GoAura](https://goaura.com/blog/camelcamelcamel-vs-keepa)
- [price-comparison-web – GitHub](https://github.com/adarsh3699/price-comparison-web)
