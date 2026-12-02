"""
Karar Destek Sistemleri - Ödev 2, Bölüm 1: Veri ön işleme
Veri seti: UCI Dermatology (366 hasta, 34 özellik, 6 sınıf)

Çalıştırma (repo kök klasöründen):
    python odev2/1_on_isleme.py
"""
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

KOK = Path(__file__).resolve().parent.parent
GIRDI = KOK / "veri" / "dermatoloji.csv"
CIKTI = KOK / "odev2" / "cikti"
CIKTI.mkdir(parents=True, exist_ok=True)

RASTGELE = 42  # sonuçların tekrarlanabilir olması için sabit tohum

SINIF_ADLARI = {
    1: "Sedef (psoriasis)",
    2: "Seboreik dermatit",
    3: "Liken planus",
    4: "Pitiriazis rosea",
    5: "Kronik dermatit",
    6: "Pitiriazis rubra pilaris",
}

# ---------------------------------------------------------------
# 1) Veriyi okuma
# ---------------------------------------------------------------
df = pd.read_csv(GIRDI)
print("Ham veri boyutu:", df.shape)

# ---------------------------------------------------------------
# 2) Eksik değerler: orijinal dosyada eksik yaşlar "?" ile gösterilmiş
# ---------------------------------------------------------------
df["age"] = pd.to_numeric(df["age"].replace("?", None))
print("Eksik yaş sayısı:", df["age"].isna().sum())

# Yaşı 0 olan bir hasta var (sedef tanılı). Yeni doğanda sedef çok nadir
# olduğu için bunu veri girişi hatası kabul edip eksik değer yapıyorum.
sifir_yas = (df["age"] == 0).sum()
df.loc[df["age"] == 0, "age"] = None
print("Yaşı 0 olan (eksik kabul edilen) kayıt:", sifir_yas)

# ---------------------------------------------------------------
# 3) Tekrarlanan satır ve değer aralığı kontrolleri
# ---------------------------------------------------------------
print("Tekrarlanan satır:", df.duplicated().sum())
bulgular = [c for c in df.columns if c not in ("age", "class", "family_history")]
assert df[bulgular].isin([0, 1, 2, 3]).all().all(), "0-3 dışında değer var"
assert df["family_history"].isin([0, 1]).all(), "family_history 0/1 değil"
print("Değer aralıkları uygun (bulgular 0-3, aile öyküsü 0/1).")

# ---------------------------------------------------------------
# 4) Özellikler (X) ve hedef (y)
# ---------------------------------------------------------------
X = df.drop(columns="class")
y = df["class"]
print("Sınıf dağılımı:", y.value_counts().sort_index().to_dict())

# ---------------------------------------------------------------
# 5) Eğitim / test ayrımı (%80 / %20, sınıf oranları korunarak)
#    Eksik değer doldurma ve ölçeklemeyi AYIRDIKTAN SONRA ve yalnızca
#    eğitim verisinden öğrenerek yapıyorum; böylece test verisinin
#    bilgisi modele sızmıyor (data leakage önlenir).
# ---------------------------------------------------------------
X_egitim, X_test, y_egitim, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=RASTGELE
)
print("Eğitim:", X_egitim.shape, "Test:", X_test.shape)

# ---------------------------------------------------------------
# 6) Eksik yaşları eğitim verisinin medyanı ile doldurma
# ---------------------------------------------------------------
medyan_yas = X_egitim["age"].median()
X_egitim = X_egitim.fillna({"age": medyan_yas})
X_test = X_test.fillna({"age": medyan_yas})
print("Eksikler eğitim medyanı ile dolduruldu:", medyan_yas)

# ---------------------------------------------------------------
# 7) Standartlaştırma (ortalama 0, standart sapma 1)
#    YSA'lar ağırlıkları gradyan iniş ile öğrendiği için özelliklerin
#    aynı ölçekte olması eğitimi hızlandırır ve kararlı hale getirir.
#    Özellikle yaş (0-75) diğer özelliklerden (0-3) çok farklı ölçekte.
# ---------------------------------------------------------------
olcekleyici = StandardScaler().fit(X_egitim)
X_egitim_olcekli = pd.DataFrame(olcekleyici.transform(X_egitim), columns=X.columns, index=X_egitim.index)
X_test_olcekli = pd.DataFrame(olcekleyici.transform(X_test), columns=X.columns, index=X_test.index)

# ---------------------------------------------------------------
# 8) Dosyalara kaydetme
# ---------------------------------------------------------------
def birlestir(Xp, yp):
    out = Xp.copy()
    out["class"] = yp
    out["class_name"] = yp.map(SINIF_ADLARI)
    return out.sort_index()

temiz = birlestir(pd.concat([X_egitim, X_test]), pd.concat([y_egitim, y_test]))
temiz.insert(0, "set", ["egitim" if i in X_egitim.index else "test" for i in temiz.index])
egitim = birlestir(X_egitim_olcekli, y_egitim)
test = birlestir(X_test_olcekli, y_test)

aciklama = pd.DataFrame(
    [
        ("1", "Ham veri okundu", "366 hasta, 34 özellik + hedef"),
        ("2", "Eksik yaşlar belirlendi", '8 yaş "?" ile işaretliydi'),
        ("3", "Hatalı yaş eksik kabul edildi", f"{sifir_yas} hastanın yaşı 0 girilmişti"),
        ("4", "Tekrar ve aralık kontrolü", "Tekrarlanan satır yok, değerler beklenen aralıkta"),
        ("5", "Eğitim/test ayrımı", f"%80/%20, katmanlı: {len(X_egitim)} eğitim, {len(X_test)} test"),
        ("6", "Eksik yaş doldurma", f"Eğitim verisinin medyanı ({medyan_yas:g}) ile"),
        ("7", "Standartlaştırma", "StandardScaler, yalnız eğitim verisinden öğrenildi"),
        ("Sayfa: temiz_veri", "Doldurulmuş, ölçeklenmemiş veri", "Tüm 366 hasta; set sütunu eğitim/test ayrımını gösterir"),
        ("Sayfa: egitim_olcekli", "Modelin eğitildiği veri", f"{len(X_egitim)} hasta, standartlaştırılmış"),
        ("Sayfa: test_olcekli", "Modelin test edildiği veri", f"{len(X_test)} hasta, standartlaştırılmış"),
    ],
    columns=["adim", "islem", "aciklama"],
)

with pd.ExcelWriter(CIKTI / "dermatoloji_on_islenmis.xlsx") as w:
    temiz.to_excel(w, sheet_name="temiz_veri", index_label="hasta_no")
    egitim.to_excel(w, sheet_name="egitim_olcekli", index_label="hasta_no")
    test.to_excel(w, sheet_name="test_olcekli", index_label="hasta_no")
    aciklama.to_excel(w, sheet_name="aciklama", index=False)

egitim.to_csv(CIKTI / "egitim_olcekli.csv", index_label="hasta_no")
test.to_csv(CIKTI / "test_olcekli.csv", index_label="hasta_no")
print("Kaydedildi:", CIKTI / "dermatoloji_on_islenmis.xlsx")
