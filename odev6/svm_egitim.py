"""
Karar Destek Sistemleri - Ödev 6: Destek vektör makinesi (SVM) ile eğitim
Ödev 2'deki ön işlenmiş (standartlaştırılmış) veriyi kullanır
(önce odev2/1_on_isleme.py çalıştırılmalıdır). SVM uzaklıklarla çalıştığı için
standartlaştırılmış veri gerekir.

Çalıştırma (repo kök klasöründen):
    python odev6/svm_egitim.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.svm import SVC

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "odev2" / "cikti"
CIKTI = KOK / "odev6" / "cikti"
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
C_DEGERLERI = [0.01, 0.1, 1, 10, 100]
IZGARA = [
    {"kernel": ["linear"], "C": C_DEGERLERI},
    {"kernel": ["rbf"], "C": C_DEGERLERI, "gamma": ["scale", 0.001, 0.01, 0.1]},
    {"kernel": ["poly"], "C": C_DEGERLERI, "degree": [2, 3], "gamma": ["scale"]},
]


def deney(ozellikler, ad):
    print(f"\n===== {ad} ({len(ozellikler)} özellik) =====")
    Xe, Xt = egitim[ozellikler], test[ozellikler]
    arama = GridSearchCV(SVC(random_state=RASTGELE), IZGARA, cv=cv, scoring="f1_macro", n_jobs=-1)
    arama.fit(Xe, y_egitim)
    model = arama.best_estimator_
    cvd = cross_validate(model, Xe, y_egitim, cv=cv, scoring=["accuracy", "f1_macro"])
    tahmin = model.predict(Xt)
    km = confusion_matrix(y_test, tahmin, labels=list(SINIF_ADLARI))
    print("Ayar sayısı:", len(arama.cv_results_["params"]))
    print("En iyi:", arama.best_params_, f"CV doğr.={cvd['test_accuracy'].mean():.4f} ± {cvd['test_accuracy'].std():.4f}")
    print(f"Destek vektörü sayısı: {model.n_support_.sum()} / {len(Xe)}")
    print(f"Eğitim doğr.: {accuracy_score(y_egitim, model.predict(Xe)):.4f}  Test doğr.: {accuracy_score(y_test, tahmin):.4f}  Test F1: {f1_score(y_test, tahmin, average='macro'):.4f}")
    print(classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), zero_division=0))
    print(km)

    izg = pd.DataFrame(arama.cv_results_)
    izg["kernel"] = izg["param_kernel"].astype(str)
    izg["C"] = izg["param_C"].astype(float)
    cekirdek = izg.groupby("kernel")["mean_test_score"].max().to_dict()
    c_etkisi = izg[izg.kernel == "linear"].set_index("C")["mean_test_score"].to_dict()
    print("Çekirdeğe göre en iyi CV F1:", {k: round(v, 4) for k, v in cekirdek.items()})
    print("Doğrusal çekirdekte C etkisi:", {k: round(v, 4) for k, v in c_etkisi.items()})
    yanlislar = [
        {"hasta_no": int(i), "gercek": SINIF_ADLARI[g], "tahmin": SINIF_ADLARI[t]}
        for i, g, t in zip(Xt.index, y_test, tahmin) if g != t
    ]
    print("Yanlışlar:", yanlislar)
    return {
        "ad": ad,
        "ayar_sayisi": len(arama.cv_results_["params"]),
        "en_iyi_ayar": {k: v for k, v in arama.best_params_.items()},
        "destek_vektoru_sayisi": int(model.n_support_.sum()),
        "cv_f1_en_iyi": arama.best_score_,
        "cv_dogruluk_ort": cvd["test_accuracy"].mean(),
        "cv_dogruluk_std": cvd["test_accuracy"].std(),
        "egitim_dogruluk": accuracy_score(y_egitim, model.predict(Xe)),
        "test_dogruluk": accuracy_score(y_test, tahmin),
        "test_f1_macro": f1_score(y_test, tahmin, average="macro"),
        "sinif_raporu": classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), output_dict=True, zero_division=0),
        "karisiklik_matrisi": km.tolist(),
        "yanlislar": yanlislar,
        "cekirdek_en_iyi_cv_f1": cekirdek,
        "dogrusal_c_etkisi": c_etkisi,
    }


tum = deney(OZELLIKLER, "Tüm özellikler")
klinik = deney(KLINIK, "Yalnız klinik özellikler")

with open(CIKTI / "sonuclar.json", "w", encoding="utf-8") as f:
    json.dump({"tum": tum, "klinik": klinik}, f, ensure_ascii=False, indent=2, default=str)

etiketler = list(SINIF_ADLARI.values())
km = np.array(tum["karisiklik_matrisi"])
fig, ax = plt.subplots(figsize=(6.5, 5.5))
ax.imshow(km, cmap="Blues")
ax.set_xticks(range(6), etiketler, rotation=40, ha="right")
ax.set_yticks(range(6), etiketler)
for i in range(6):
    for j in range(6):
        ax.text(j, i, km[i, j], ha="center", va="center", color="white" if km[i, j] > km.max() / 2 else "black")
ax.set_xlabel("Tahmin edilen sınıf")
ax.set_ylabel("Gerçek sınıf")
ax.set_title("SVM karışıklık matrisi (test verisi)")
fig.tight_layout()
fig.savefig(CIKTI / "svm_karisiklik_matrisi.png", dpi=150)
print("\nSonuçlar ve grafikler kaydedildi:", CIKTI)
