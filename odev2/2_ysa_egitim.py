"""
Karar Destek Sistemleri - Ödev 2, Bölüm 2: Yapay sinir ağı (YSA) ile eğitim
Önce 1_on_isleme.py çalıştırılmalıdır.

Çalıştırma (repo kök klasöründen):
    python odev2/2_ysa_egitim.py
"""
import json
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.neural_network import MLPClassifier

warnings.filterwarnings("ignore", category=ConvergenceWarning)

KOK = Path(__file__).resolve().parent.parent
CIKTI = KOK / "odev2" / "cikti"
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

# ---------------------------------------------------------------
# Ön işlenmiş veriyi okuma
# ---------------------------------------------------------------
egitim = pd.read_csv(CIKTI / "egitim_olcekli.csv", index_col="hasta_no")
test = pd.read_csv(CIKTI / "test_olcekli.csv", index_col="hasta_no")
OZELLIKLER = [c for c in egitim.columns if c not in ("class", "class_name")]
X_egitim, y_egitim = egitim[OZELLIKLER], egitim["class"]
X_test, y_test = test[OZELLIKLER], test["class"]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RASTGELE)

# Denenecek YSA ayarları (hiperparametre ızgarası)
IZGARA = {
    "hidden_layer_sizes": [(10,), (20,), (50,), (100,), (50, 25), (100, 50)],
    "activation": ["relu", "tanh", "logistic"],
    "alpha": [0.0001, 0.001, 0.01],  # L2 düzenlileştirme katsayısı
}


def ysa_kur():
    return MLPClassifier(
        solver="adam",
        learning_rate_init=0.001,
        max_iter=2000,
        random_state=RASTGELE,
    )


def deney(ozellikler, ad):
    """Izgara araması + en iyi modelin test sonuçları."""
    print(f"\n===== {ad}: {len(ozellikler)} özellik =====")
    Xe, Xt = X_egitim[ozellikler], X_test[ozellikler]

    # 1) Eğitim verisi üzerinde 5 katlı çapraz doğrulama ile en iyi ayarı arama
    t0 = time.time()
    arama = GridSearchCV(
        ysa_kur(), IZGARA, cv=cv, scoring="f1_macro", n_jobs=-1, return_train_score=False
    )
    arama.fit(Xe, y_egitim)
    print(f"Izgara araması: {len(arama.cv_results_['params'])} ayar, {time.time() - t0:.1f} sn")
    print("En iyi ayar:", arama.best_params_, "CV macro F1:", round(arama.best_score_, 4))

    sonuc = pd.DataFrame(arama.cv_results_)
    sonuc["ayar"] = sonuc["params"].map(
        lambda p: f"{p['hidden_layer_sizes']} {p['activation']} alpha={p['alpha']}"
    )

    # 2) En iyi ayarın çapraz doğrulama doğruluğu (ortalama ± std)
    en_iyi = ysa_kur().set_params(**arama.best_params_)
    cvd = cross_validate(en_iyi, Xe, y_egitim, cv=cv, scoring=["accuracy", "f1_macro"])

    # 3) En iyi modeli tüm eğitim verisiyle eğitip test verisinde değerlendirme
    model = ysa_kur().set_params(**arama.best_params_).fit(Xe, y_egitim)
    tahmin = model.predict(Xt)
    egitim_dogruluk = accuracy_score(y_egitim, model.predict(Xe))
    test_dogruluk = accuracy_score(y_test, tahmin)
    rapor = classification_report(
        y_test, tahmin, target_names=list(SINIF_ADLARI.values()), output_dict=True, zero_division=0
    )
    km = confusion_matrix(y_test, tahmin, labels=list(SINIF_ADLARI))
    print(f"Eğitim doğruluğu: {egitim_dogruluk:.4f}  Test doğruluğu: {test_dogruluk:.4f}")
    print(classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), zero_division=0))
    print("Karışıklık matrisi:\n", km)

    yanlislar = [
        {"hasta_no": int(i), "gercek": SINIF_ADLARI[g], "tahmin": SINIF_ADLARI[t]}
        for i, g, t in zip(Xt.index, y_test, tahmin)
        if g != t
    ]
    return {
        "ad": ad,
        "ozellik_sayisi": len(ozellikler),
        "ayar_sayisi": len(sonuc),
        "en_iyi_ayar": {k: str(v) for k, v in arama.best_params_.items()},
        "cv_f1_macro_en_iyi": arama.best_score_,
        "cv_dogruluk_ort": cvd["test_accuracy"].mean(),
        "cv_dogruluk_std": cvd["test_accuracy"].std(),
        "cv_f1_ort": cvd["test_f1_macro"].mean(),
        "cv_f1_std": cvd["test_f1_macro"].std(),
        "egitim_dogruluk": egitim_dogruluk,
        "test_dogruluk": test_dogruluk,
        "test_f1_macro": f1_score(y_test, tahmin, average="macro"),
        "test_f1_agirlikli": f1_score(y_test, tahmin, average="weighted"),
        "iterasyon": int(model.n_iter_),
        "kayip_egrisi": [float(v) for v in model.loss_curve_],
        "sinif_raporu": rapor,
        "karisiklik_matrisi": km.tolist(),
        "yanlislar": yanlislar,
        "katman_agirlik_sekilleri": [list(w.shape) for w in model.coefs_],
        "parametre_sayisi": int(sum(w.size for w in model.coefs_) + sum(b.size for b in model.intercepts_)),
        "izgara": sonuc[["ayar", "mean_test_score", "std_test_score", "rank_test_score"]]
        .sort_values("rank_test_score")
        .to_dict("records"),
    }, model


tum, model_tum = deney(OZELLIKLER, "Tüm özellikler")
klinik, model_klinik = deney(KLINIK, "Yalnız klinik özellikler")

# Mimari karşılaştırması: her gizli katman yapısının en iyi CV skoru
izg = pd.DataFrame(tum["izgara"])
izg["mimari"] = izg["ayar"].str.extract(r"^(\(.*?\))", expand=False)
mimari = izg.sort_values("mean_test_score", ascending=False).groupby("mimari", sort=False).first()
print("\nMimariye göre en iyi CV macro F1:")
print(mimari[["ayar", "mean_test_score", "std_test_score"]])
tum["mimari_ozet"] = mimari.reset_index()[["mimari", "ayar", "mean_test_score", "std_test_score"]].to_dict("records")
izg["aktivasyon"] = izg["ayar"].str.extract(r"\) (\w+) ", expand=False)
tum["aktivasyon_ozet"] = izg.groupby("aktivasyon")["mean_test_score"].agg(["max", "mean"]).reset_index().to_dict("records")

with open(CIKTI / "sonuclar.json", "w", encoding="utf-8") as f:
    json.dump({"tum": tum, "klinik": klinik}, f, ensure_ascii=False, indent=2, default=float)

# ---------------------------------------------------------------
# Grafikler (rapora eklemek için)
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(range(1, len(tum["kayip_egrisi"]) + 1), tum["kayip_egrisi"], label="Tüm özellikler")
ax.plot(range(1, len(klinik["kayip_egrisi"]) + 1), klinik["kayip_egrisi"], label="Yalnız klinik", alpha=0.7)
ax.set_xlabel("Epok (iterasyon)")
ax.set_ylabel("Eğitim kaybı (log-loss)")
ax.set_title("YSA eğitim kaybı")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(CIKTI / "kayip_egrisi.png", dpi=150)

fig, ax = plt.subplots(figsize=(6.5, 5.5))
km = np.array(tum["karisiklik_matrisi"])
ax.imshow(km, cmap="Blues")
etiketler = list(SINIF_ADLARI.values())
ax.set_xticks(range(6), etiketler, rotation=40, ha="right")
ax.set_yticks(range(6), etiketler)
for i in range(6):
    for j in range(6):
        ax.text(j, i, km[i, j], ha="center", va="center", color="white" if km[i, j] > km.max() / 2 else "black")
ax.set_xlabel("Tahmin edilen sınıf")
ax.set_ylabel("Gerçek sınıf")
ax.set_title("Karışıklık matrisi (test verisi, tüm özellikler)")
fig.tight_layout()
fig.savefig(CIKTI / "karisiklik_matrisi.png", dpi=150)
print("\nSonuçlar ve grafikler kaydedildi:", CIKTI)
