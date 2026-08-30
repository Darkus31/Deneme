# Yol Haritası (Checkpoint'li MVP Planı)

Bu yol haritası, [`arastirma-raporu.md`](arastirma-raporu.md)'ndaki bulgulara dayanır. Her faz bağımsız bir
checkpoint'tir: bir önceki faz bitmeden sonrakine geçilmez, her fazın somut bir çıktısı ve "durdurma noktası" vardır
(bir sonraki oturuma/kişiye kesintisiz devredilebilir).

## Faz 0 — Kapsam ve hukuki netleştirme (1 hafta)
- Hedef kategori(ler) belirle (öneri: elektronik — barkodlu, GTIN eşleştirmesi kolay).
- Hedeflenen 3-5 e-ticaret sitesi belirle.
- Awin/Admitad gibi affiliate ağlarına ve varsa hedef sitelerin doğrudan partner programlarına başvuru yap.
- Scraping'e başvurulacaksa (feed kapsamayan kaynaklar için) hukuki danışmanlık al ve ToS/robots.txt taraması yap.
- **Çıktı**: Onaylı/başvurulmuş en az 1 affiliate ağı erişimi + hedef kategori/site listesi dokümanı.

## Faz 1 — Veri modeli ve tekli kaynak entegrasyonu (1-2 hafta)
- `Product`, `Offer`, `PriceHistory` veri modelini kur (bkz. rapor §5).
- Tek bir affiliate feed kaynağını uçtan uca bağla: indirme → parse → normalize → DB'ye yazma.
- **Çıktı**: Tek kaynaktan gelen ürünlerin veritabanında göründüğü, manuel doğrulanabilir bir pipeline.

## Faz 2 — Çoklu kaynak + ürün eşleştirme (2-3 hafta)
- 2-3 kaynak daha ekle.
- GTIN/EAN tabanlı deterministik eşleştirmeyi devreye al (fuzzy/AI eşleştirme bu fazda YOK — kapsam dışı tutulur).
- Aynı üründe birden fazla teklif (offer) gösteren bir ürün detay sayfası/endpoint'i.
- **Çıktı**: Aynı ürünün ≥2 kaynaktan fiyatının tek kartta göründüğü demo.

## Faz 3 — Fırsat skorlama + arama/liste API'si (1-2 hafta)
- Fiyat geçmişine dayalı fırsat skorunu hesapla (rapor §4).
- "Bugünün en iyi fırsatları" listesi + temel arama/filtre API'si.
- **Çıktı**: Skora göre sıralanmış, en az 50-100 ürünlük canlı bir fırsat listesi.

## Faz 4 — Kullanıcı yüzü (frontend) + bildirim (2 hafta)
- Basit bir arama/liste/detay arayüzü (Next.js önerilir).
- Fiyat düşüş bildirimi (e-posta) — kullanıcı bir ürünü/hedef fiyatı takibe alabilsin.
- **Çıktı**: Uçtan uca kullanılabilir MVP (kullanıcı arar → fırsatları görür → takibe alır → bildirim alır).

## Faz 5 — Sertleştirme ve ölçek hazırlığı (sürekli)
- Fuzzy/AI ürün eşleştirme (barkodsuz kategoriler için).
- Arama motorunu Meilisearch/Elasticsearch'e taşıma (gerekirse).
- İzleme/alerting, hız sınırlama, kaynak sağlık kontrolleri (feed koptuğunda uyarı).
- Ek kaynak/kategori genişlemesi.

---

## Checkpoint disiplini (token/oturum bütçesi için)

Bu proje, oturum başına sınırlı bir kullanım bütçesiyle (5 saatlik pencere) yürütülüyor. Bunu yönetmek için:

1. **Her faz kendi içinde tamamlanabilir ve commit'lenebilir** olacak şekilde tasarlandı — bir fazın ortasında
   bütçe biterse, en son commit her zaman çalışır/tutarlı bir durumdadır (yarım kalan kod bırakılmaz).
2. Bir fazı bitirmeden bütçe azaldığı görülürse: **fazı küçült** (örn. Faz 2'de 3 kaynak yerine 1 kaynakla devam et),
   iş büyütülmez.
3. Her checkpoint sonunda: (a) değişiklikler commit + push edilir, (b) bu dosyada "Durum" bölümü güncellenir ki
   sıradaki oturum kaldığı yerden devam edebilsin.

### Durum

- [x] Faz 0 — Araştırma tamamlandı (bu depo). Affiliate ağı başvurusu ve nihai kategori/site seçimi kullanıcı
      kararına bağlı — sonraki adım budur.
- [ ] Faz 1
- [ ] Faz 2
- [ ] Faz 3
- [ ] Faz 4
- [ ] Faz 5
