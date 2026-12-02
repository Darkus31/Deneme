"""
Karar Destek Sistemleri - Ödev 3: Random forest (RF) ve KNN ile eğitim
Ödev 2'deki ön işlenmiş veriyi kullanır (önce odev2/1_on_isleme.py çalıştırılmalıdır).

Çalıştırma (repo kök klasöründen):
    python odev3/rf_knn_egitim.py
"""
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.neighbors import KNeighborsClassifier

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "odev2" / "cikti"
CIKTI = KOK / "odev3" / "cikti"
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

egitim = pd.read_csv(VERI / "egitim_olcekli.csv", index_col="hasta_no")
test = pd.read_csv(VERI / "test_olcekli.csv", index_col="hasta_no")
OZELLIKLER = [c for c in egitim.columns if c not in ("class", "class_name")]
y_egitim, y_test = egitim["class"], test["class"]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RASTGELE)

# ---------------------------------------------------------------
# Algoritmalar ve denenecek hiperparametreler
# ---------------------------------------------------------------
ALGORITMALAR = {
    "RF": (
        RandomForestClassifier(random_state=RASTGELE, oob_score=True, n_jobs=1),
        {
            "n_estimators": [100, 300, 500],          # ağaç sayısı
            "max_depth": [None, 5, 10],               # ağaç derinliği sınırı
            "max_features": ["sqrt", "log2"],         # her bölünmede bakılan özellik sayısı
            "min_samples_leaf": [1, 2, 4],            # bir yapraktaki en az hasta sayısı
        },
    ),
    "KNN": (
        KNeighborsClassifier(),
        {
            "n_neighbors": list(range(1, 26)),        # komşu sayısı k
            "weights": ["uniform", "distance"],       # komşuların oy ağırlığı
            "metric": ["euclidean", "manhattan"],     # uzaklık ölçüsü
        },
    ),
}


def deney(algoritma, ozellikler, ad):
    print(f"\n===== {algoritma} | {ad} ({len(ozellikler)} özellik) =====")
    taban, izgara = ALGORITMALAR[algoritma]
    Xe, Xt = egitim[ozellikler], test[ozellikler]

    # 1) Eğitim verisinde 5 katlı çapraz doğrulama ile ızgara araması
    t0 = time.time()
    arama = GridSearchCV(taban, izgara, cv=cv, scoring="f1_macro", n_jobs=-1)
    arama.fit(Xe, y_egitim)
    sure = time.time() - t0
    print(f"{len(arama.cv_results_['params'])} ayar, {sure:.1f} sn. En iyi: {arama.best_params_}  CV F1={arama.best_score_:.4f}")

    # 2) En iyi ayarın çapraz doğrulama doğruluğu
    cvd = cross_validate(arama.best_estimator_, Xe, y_egitim, cv=cv, scoring=["accuracy", "f1_macro"])

    # 3) Test verisinde değerlendirme (best_estimator_ tüm eğitim verisiyle yeniden eğitilmiştir)
    model = arama.best_estimator_
    t0 = time.time()
    tahmin = model.predict(Xt)
    tahmin_suresi = time.time() - t0
    km = confusion_matrix(y_test, tahmin, labels=list(SINIF_ADLARI))
    rapor = classification_report(
        y_test, tahmin, target_names=list(SINIF_ADLARI.values()), output_dict=True, zero_division=0
    )
    print(f"Eğitim doğr.: {accuracy_score(y_egitim, model.predict(Xe)):.4f}  Test doğr.: {accuracy_score(y_test, tahmin):.4f}  Test F1: {f1_score(y_test, tahmin, average='macro'):.4f}")
    print(classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), zero_division=0))
    print(km)

    sonuc = {
        "algoritma": algoritma,
        "ad": ad,
        "ayar_sayisi": len(arama.cv_results_["params"]),
        "arama_suresi_sn": sure,
        "en_iyi_ayar": {k: (v if v is None or isinstance(v, (int, float, str)) else str(v)) for k, v in arama.best_params_.items()},
        "cv_f1_en_iyi": arama.best_score_,
        "cv_dogruluk_ort": cvd["test_accuracy"].mean(),
        "cv_dogruluk_std": cvd["test_accuracy"].std(),
        "cv_f1_ort": cvd["test_f1_macro"].mean(),
        "cv_f1_std": cvd["test_f1_macro"].std(),
        "egitim_dogruluk": accuracy_score(y_egitim, model.predict(Xe)),
        "test_dogruluk": accuracy_score(y_test, tahmin),
        "test_f1_macro": f1_score(y_test, tahmin, average="macro"),
        "test_f1_agirlikli": f1_score(y_test, tahmin, average="weighted"),
        "tahmin_suresi_ms": tahmin_suresi * 1000,
        "sinif_raporu": rapor,
        "karisiklik_matrisi": km.tolist(),
        "yanlislar": [
            {"hasta_no": int(i), "gercek": SINIF_ADLARI[g], "tahmin": SINIF_ADLARI[t]}
            for i, g, t in zip(Xt.index, y_test, tahmin) if g != t
        ],
    }
    izg = pd.DataFrame(arama.cv_results_)
    if algoritma == "RF":
        sonuc["oob_skoru"] = model.oob_score_
        onem = pd.Series(model.feature_importances_, index=ozellikler).sort_values(ascending=False)
        sonuc["ozellik_onemleri"] = [{"ozellik": k, "onem": float(v)} for k, v in onem.items()]
        print("OOB skoru:", round(model.oob_score_, 4))
        print("En önemli 10 özellik:\n", onem.head(10).round(4))
        # Ağaç sayısının ve derinliğin etkisi (diğer ayarların en iyisi alınarak)
        izg["n_estimators"] = izg["param_n_estimators"]
        izg["max_depth"] = izg["param_max_depth"].map(lambda v: "sinirsiz" if v is None or pd.isna(v) else str(int(v)))
        sonuc["agac_etkisi"] = izg.groupby("n_estimators")["mean_test_score"].max().to_dict()
        sonuc["derinlik_etkisi"] = izg.groupby("max_depth")["mean_test_score"].max().to_dict()
        print("Ağaç sayısı etkisi:", sonuc["agac_etkisi"])
        print("Derinlik etkisi:", sonuc["derinlik_etkisi"])
    else:
        izg["k"] = izg["param_n_neighbors"].astype(int)
        izg["w"] = izg["param_weights"].astype(str)
        izg["m"] = izg["param_metric"].astype(str)
        sonuc["k_egrisi"] = [
            {"k": int(r.k), "agirlik": r.w, "metrik": r.m, "f1": float(r.mean_test_score), "std": float(r.std_test_score)}
            for r in izg.itertuples()
        ]
        en = izg.sort_values("mean_test_score", ascending=False)
        print("En iyi 5 KNN ayarı:\n", en[["k", "w", "m", "mean_test_score"]].head(5))
        print("k=1 en iyi:", en[en.k == 1].mean_test_score.max(), " k=25 en iyi:", en[en.k == 25].mean_test_score.max())
        print("Metrik/ağırlık en iyi:", en.groupby(["m", "w"]).mean_test_score.max().to_dict())
    return sonuc, model


sonuclar = {}
modeller = {}
for alg in ("RF", "KNN"):
    sonuclar[f"{alg}_tum"], modeller[f"{alg}_tum"] = deney(alg, OZELLIKLER, "Tüm özellikler")
    sonuclar[f"{alg}_klinik"], modeller[f"{alg}_klinik"] = deney(alg, KLINIK, "Yalnız klinik özellikler")

with open(CIKTI / "sonuclar.json", "w", encoding="utf-8") as f:
    json.dump(sonuclar, f, ensure_ascii=False, indent=2, default=float)

# ---------------------------------------------------------------
# Grafikler
# ---------------------------------------------------------------
onem = pd.DataFrame(sonuclar["RF_tum"]["ozellik_onemleri"]).head(15)[::-1]
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(onem["ozellik"], onem["onem"], color="#2a6fdb")
ax.set_xlabel("Özellik önemi (ortalama safsızlık azalması)")
ax.set_title("Random forest: en önemli 15 özellik")
fig.tight_layout()
fig.savefig(CIKTI / "rf_ozellik_onemleri.png", dpi=150)

kd = pd.DataFrame(sonuclar["KNN_tum"]["k_egrisi"])
fig, ax = plt.subplots(figsize=(7, 4))
for (m, w), g in kd.groupby(["metrik", "agirlik"]):
    g = g.sort_values("k")
    ax.plot(g["k"], g["f1"], marker="o", ms=3, label=f"{m}, {w}")
ax.set_xlabel("k (komşu sayısı)")
ax.set_ylabel("5 katlı CV macro F1")
ax.set_title("KNN: k değerine göre çapraz doğrulama başarısı")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(CIKTI / "knn_k_secimi.png", dpi=150)

etiketler = list(SINIF_ADLARI.values())
for alg in ("RF", "KNN"):
    km = np.array(sonuclar[f"{alg}_tum"]["karisiklik_matrisi"])
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.imshow(km, cmap="Blues")
    ax.set_xticks(range(6), etiketler, rotation=40, ha="right")
    ax.set_yticks(range(6), etiketler)
    for i in range(6):
        for j in range(6):
            ax.text(j, i, km[i, j], ha="center", va="center", color="white" if km[i, j] > km.max() / 2 else "black")
    ax.set_xlabel("Tahmin edilen sınıf")
    ax.set_ylabel("Gerçek sınıf")
    ax.set_title(f"{alg} karışıklık matrisi (test verisi)")
    fig.tight_layout()
    fig.savefig(CIKTI / f"{alg.lower()}_karisiklik_matrisi.png", dpi=150)

print("\nSonuçlar ve grafikler kaydedildi:", CIKTI)
