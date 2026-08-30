# Fırsat Radarı — Fiyat Karşılaştırma Araştırma Projesi

Bu depo, Cimri.com ve Akakçe.com benzeri bir **fiyat karşılaştırma / en iyi fırsat bulucu** yapısı kurmak için yapılan
araştırmayı ve önerilen teknik yol haritasını içerir.

## İçindekiler

- [`docs/arastirma-raporu.md`](docs/arastirma-raporu.md) — Rakip analizi, veri kaynağı stratejisi (API/affiliate feed vs.
  scraping), hukuki değerlendirme, ürün eşleştirme (product matching) ve "en iyi fırsat" skorlama mantığı, önerilen
  teknik mimari ve teknoloji yığını.
- [`docs/yol-haritasi.md`](docs/yol-haritasi.md) — Checkpoint'li MVP yol haritası (fazlar, çıktı kriterleri, riskler).

## Özet

Cimri ve Akakçe gibi siteler ürünleri kendileri satmıyor; e-ticaret sitelerinden (Trendyol, Hepsiburada, N11, vb.)
**affiliate/partner anlaşmalarıyla** veya **API/feed** üzerinden ürün ve fiyat verisi çekip, kullanıcıyı orijinal
satıcıya yönlendiriyor ve tıklama/satış başına komisyon alıyorlar. Aynı modeli kurmak için üç temel bileşen gerekiyor:

1. **Veri toplama katmanı** — affiliate ağları (Awin, Admitad vb.) ve/veya doğrudan mağaza API'leri üzerinden ürün/fiyat
   feed'leri; yasal ve sürdürülebilir olmayan durumlarda ölçülü web scraping.
2. **Ürün eşleştirme ve normalizasyon** — farklı sitelerdeki aynı ürünü GTIN/EAN/MPN ve/veya bulanık metin+görsel
   eşleştirmeyle tekilleştirme.
3. **Fırsat skorlama ve sunum** — fiyat geçmişine dayalı "gerçek indirim mi" analizi, sıralama algoritması, arama/filtre
   ve bildirim (fiyat düşüşü alarmı) katmanı.

Detaylar için araştırma raporuna bakın.
