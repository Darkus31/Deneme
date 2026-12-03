"""
Karar Destek Sistemleri - Ödev 4: Naive Bayes ile eğitim
Ödev 2'deki ön işlenmiş veriyi ve aynı eğitim/test ayrımını kullanır
(önce odev2/1_on_isleme.py çalıştırılmalıdır).

Naive Bayes'in dört türünü denedim. Türler veriyi farklı biçimde istediği için:
  - GaussianNB    : standartlaştırılmış veri (her özellik sınıf içinde normal dağılım varsayılır)
  - CategoricalNB : ölçeklenmemiş 0-3 puanlar (her puan bir kategori), yaş 5 gruba ayrılarak
  - MultinomialNB : ölçeklenmemiş 0-3 puanlar "sayım" gibi, yaş 5 gruba ayrılarak
  - BernoulliNB   : bulgu var (>0) / yok (0) biçiminde ikili veri

Çalıştırma (repo kök klasöründen):
    python odev4/naive_bayes_egitim.py
"""
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.naive_bayes import BernoulliNB, CategoricalNB, GaussianNB, MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import KBinsDiscretizer

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "odev2" / "cikti"
CIKTI = KOK / "odev4" / "cikti"
CIKTI.mkdir(parents=True, exist_ok=True)
RASTGELE = 42

SINIF_ADLARI = {
    1: "Sedef",
    2: "Seboreik dermatit",
    3: "Liken planus",
    4: "Pitiriazis rosea",
    5: "Kronik dermatit",
    6: "Pitiriazis rubra pilaris",
}
KLINIK = [
    "erythema", "scaling", "definite_borders", "itching", "koebner_phenomenon",
    "polygonal_papules", "follicular_papules", "oral_mucosal_involvement",
    "knee_and_elbow_involvement", "scalp_involvement", "family_history", "age",
]

# Standartlaştırılmış veri (GaussianNB için) ve ölçeklenmemiş, yaşları doldurulmuş veri (diğerleri için).
# İkisi de Ödev 2'deki aynı 292 eğitim / 74 test hastasını içerir.
egitim_olcekli = pd.read_csv(VERI / "egitim_olcekli.csv", index_col="hasta_no")
test_olcekli = pd.read_csv(VERI / "test_olcekli.csv", index_col="hasta_no")
temiz = pd.read_excel(VERI / "dermatoloji_on_islenmis.xlsx", sheet_name="temiz_veri", index_col="hasta_no")
egitim_ham = temiz[temiz["set"] == "egitim"].loc[egitim_olcekli.index]
test_ham = temiz[temiz["set"] == "test"].loc[test_olcekli.index]

OZELLIKLER = [c for c in egitim_olcekli.columns if c not in ("class", "class_name")]
y_egitim, y_test = egitim_olcekli["class"], test_olcekli["class"]
assert (y_egitim == egitim_ham["class"]).all() and (y_test == test_ham["class"]).all()

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RASTGELE)


def yas_gruplu(model, ozellikler):
    """Yaşı eğitim verisinin dilimlerine göre 5 gruba ayırır (0-4), diğer özellikleri olduğu gibi bırakır."""
    donustur = ColumnTransformer(
        [("yas", KBinsDiscretizer(n_bins=5, encode="ordinal", strategy="quantile", quantile_method="averaged_inverted_cdf"), ["age"])],
        remainder="passthrough",
    ) if "age" in ozellikler else "passthrough"
    return Pipeline([("donustur", donustur), ("nb", model)])


# (model, ızgara, kullanılan veri)
TURLER = {
    "GaussianNB": (
        lambda oz: Pipeline([("nb", GaussianNB())]),
        {"nb__var_smoothing": list(np.logspace(-12, 0, 13))},
        "olcekli",
    ),
    "CategoricalNB": (
        # min_categories=5: test verisinde eğitimde hiç görülmeyen bir puan çıkarsa hata vermesin
        lambda oz: yas_gruplu(CategoricalNB(min_categories=5), oz),
        {"nb__alpha": [0.01, 0.1, 0.5, 1.0, 2.0, 5.0]},
        "ham",
    ),
    "MultinomialNB": (
        lambda oz: yas_gruplu(MultinomialNB(), oz),
        {"nb__alpha": [0.01, 0.1, 0.5, 1.0, 2.0, 5.0]},
        "ham",
    ),
    "BernoulliNB": (
        lambda oz: Pipeline([("nb", BernoulliNB(binarize=0.5))]),  # 0 -> yok, 1-3 -> var
        {"nb__alpha": [0.01, 0.1, 0.5, 1.0, 2.0, 5.0]},
        "ham",
    ),
}


def veri(tur, ozellikler):
    kaynak = TURLER[tur][2]
    if kaynak == "olcekli":
        return egitim_olcekli[ozellikler], test_olcekli[ozellikler]
    Xe, Xt = egitim_ham[ozellikler], test_ham[ozellikler]
    if tur == "BernoulliNB" and "age" in ozellikler:  # yaşın var/yok karşılığı olmadığı için çıkarıldı
        Xe, Xt = Xe.drop(columns="age"), Xt.drop(columns="age")
    return Xe.astype(int) if tur != "BernoulliNB" else Xe, Xt.astype(int) if tur != "BernoulliNB" else Xt


def deney(tur, ozellikler, ad):
    print(f"\n===== {tur} | {ad} ({len(ozellikler)} özellik) =====")
    kur, izgara, _ = TURLER[tur]
    Xe, Xt = veri(tur, ozellikler)

    # 1) Eğitim verisinde 5 katlı çapraz doğrulama ile ızgara araması
    t0 = time.time()
    arama = GridSearchCV(kur(ozellikler), izgara, cv=cv, scoring="f1_macro", n_jobs=-1)
    arama.fit(Xe, y_egitim)
    sure = time.time() - t0
    cvd = cross_validate(arama.best_estimator_, Xe, y_egitim, cv=cv, scoring=["accuracy", "f1_macro"])
    print(f"En iyi: {arama.best_params_}  CV doğr.={cvd['test_accuracy'].mean():.4f} ± {cvd['test_accuracy'].std():.4f}  CV F1={arama.best_score_:.4f}")

    # 2) Test verisinde değerlendirme
    model = arama.best_estimator_
    tahmin = model.predict(Xt)
    olasilik = model.predict_proba(Xt)
    km = confusion_matrix(y_test, tahmin, labels=list(SINIF_ADLARI))
    print(f"Eğitim doğr.: {accuracy_score(y_egitim, model.predict(Xe)):.4f}  Test doğr.: {accuracy_score(y_test, tahmin):.4f}  Test F1: {f1_score(y_test, tahmin, average='macro'):.4f}")
    print(classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), zero_division=0))
    print(km)

    yanlislar = []
    for j, (i, g, t) in enumerate(zip(Xt.index, y_test, tahmin)):
        if g != t:
            yanlislar.append({
                "hasta_no": int(i), "gercek": SINIF_ADLARI[g], "tahmin": SINIF_ADLARI[t],
                "tahmin_olasiligi": float(olasilik[j].max()),
                "gercek_sinif_olasiligi": float(olasilik[j][list(model.classes_).index(g)]),
            })
    print("Yanlışlar:", yanlislar)
    guven = olasilik.max(axis=1)
    return {
        "tur": tur,
        "ad": ad,
        "ozellik_sayisi": Xe.shape[1],
        "ayar_sayisi": len(arama.cv_results_["params"]),
        "arama_suresi_sn": sure,
        "en_iyi_ayar": {k.replace("nb__", ""): float(v) for k, v in arama.best_params_.items()},
        "izgara": [
            {"ayar": {k.replace("nb__", ""): float(v) for k, v in p.items()}, "f1": float(m), "std": float(s)}
            for p, m, s in zip(arama.cv_results_["params"], arama.cv_results_["mean_test_score"], arama.cv_results_["std_test_score"])
        ],
        "cv_f1_en_iyi": arama.best_score_,
        "cv_dogruluk_ort": cvd["test_accuracy"].mean(),
        "cv_dogruluk_std": cvd["test_accuracy"].std(),
        "cv_f1_ort": cvd["test_f1_macro"].mean(),
        "cv_f1_std": cvd["test_f1_macro"].std(),
        "egitim_dogruluk": accuracy_score(y_egitim, model.predict(Xe)),
        "test_dogruluk": accuracy_score(y_test, tahmin),
        "test_f1_macro": f1_score(y_test, tahmin, average="macro"),
        "sinif_raporu": classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), output_dict=True, zero_division=0),
        "karisiklik_matrisi": km.tolist(),
        "yanlislar": yanlislar,
        "dogru_tahmin_guveni_ort": float(guven[tahmin == y_test].mean()),
        "dogru_tahmin_guveni_min": float(guven[tahmin == y_test].min()),
        "guven_099_ustu_orani": float((guven > 0.99).mean()),
    }, model


sonuclar, modeller = {}, {}
for tur in TURLER:
    sonuclar[f"{tur}_tum"], modeller[f"{tur}_tum"] = deney(tur, OZELLIKLER, "Tüm özellikler")

# En iyi türü çapraz doğrulama F1'ine göre seçiyorum (test sonucuna bakarak seçmek hile olur)
en_iyi_tur = max(TURLER, key=lambda t: sonuclar[f"{t}_tum"]["cv_f1_en_iyi"])
print("\nÇapraz doğrulamaya göre en iyi tür:", en_iyi_tur)
for tur in TURLER:
    sonuclar[f"{tur}_klinik"], modeller[f"{tur}_klinik"] = deney(tur, KLINIK, "Yalnız klinik özellikler")
sonuclar["en_iyi_tur"] = en_iyi_tur

# Ayırt edici özellikler: en iyi CategoricalNB / Gaussian modelinde sınıflar arası farkın en büyük olduğu özellikler
g = modeller["GaussianNB_tum"].named_steps["nb"]
ortalama = pd.DataFrame(g.theta_, index=[SINIF_ADLARI[c] for c in g.classes_], columns=OZELLIKLER)
ayrim = (ortalama.max() - ortalama.min()).sort_values(ascending=False)
sonuclar["gauss_sinif_ortalamalari_fark"] = ayrim.round(4).to_dict()
print("\nSınıf ortalamaları arasındaki en büyük fark (standart birim):\n", ayrim.head(10).round(2))

with open(CIKTI / "sonuclar.json", "w", encoding="utf-8") as f:
    json.dump(sonuclar, f, ensure_ascii=False, indent=2, default=float)

# ---------------------------------------------------------------
# Grafikler
# ---------------------------------------------------------------
turler = list(TURLER)
fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(turler))
ax.bar(x - 0.2, [sonuclar[f"{t}_tum"]["cv_dogruluk_ort"] for t in turler], 0.4,
       yerr=[sonuclar[f"{t}_tum"]["cv_dogruluk_std"] for t in turler], capsize=4, label="5 katlı CV doğruluğu", color="#9aa5b1")
ax.bar(x + 0.2, [sonuclar[f"{t}_tum"]["test_dogruluk"] for t in turler], 0.4, label="Test doğruluğu", color="#2a6fdb")
ax.set_xticks(x, turler)
ax.set_ylim(0.5, 1.0)
ax.set_ylabel("Doğruluk")
ax.set_title("Naive Bayes türlerinin karşılaştırması (tüm özellikler)")
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(CIKTI / "nb_turleri.png", dpi=150)

etiketler = list(SINIF_ADLARI.values())
km = np.array(sonuclar[f"{en_iyi_tur}_tum"]["karisiklik_matrisi"])
fig, ax = plt.subplots(figsize=(6.5, 5.5))
ax.imshow(km, cmap="Blues")
ax.set_xticks(range(6), etiketler, rotation=40, ha="right")
ax.set_yticks(range(6), etiketler)
for i in range(6):
    for j in range(6):
        ax.text(j, i, km[i, j], ha="center", va="center", color="white" if km[i, j] > km.max() / 2 else "black")
ax.set_xlabel("Tahmin edilen sınıf")
ax.set_ylabel("Gerçek sınıf")
ax.set_title(f"{en_iyi_tur} karışıklık matrisi (test verisi)")
fig.tight_layout()
fig.savefig(CIKTI / "nb_karisiklik_matrisi.png", dpi=150)

print("\nSonuçlar ve grafikler kaydedildi:", CIKTI)
