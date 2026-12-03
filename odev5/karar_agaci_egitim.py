"""
Karar Destek Sistemleri - Ödev 5: Karar ağacı ile eğitim
Ödev 2'deki aynı eğitim/test ayrımını kullanır (önce odev2/1_on_isleme.py çalıştırılmalıdır).
Karar ağacı ölçeklemeye ihtiyaç duymadığı için ölçeklenmemiş (yaşları doldurulmuş) veriyi
kullandım; böylece ağaçtaki eşikler gerçek 0-3 puanları ve yaş olarak okunabiliyor.

Çalıştırma (repo kök klasöründen):
    python odev5/karar_agaci_egitim.py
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
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "odev2" / "cikti"
CIKTI = KOK / "odev5" / "cikti"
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

temiz = pd.read_excel(VERI / "dermatoloji_on_islenmis.xlsx", sheet_name="temiz_veri", index_col="hasta_no")
egitim = temiz[temiz["set"] == "egitim"]
test = temiz[temiz["set"] == "test"]
OZELLIKLER = [c for c in temiz.columns if c not in ("set", "class", "class_name")]
y_egitim, y_test = egitim["class"], test["class"]
print("Eğitim:", len(egitim), "Test:", len(test))

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RASTGELE)
IZGARA = {
    "criterion": ["gini", "entropy"],          # bölünme ölçütü
    "max_depth": [2, 3, 4, 5, 6, 7, 8, 10, None],  # ağacın en fazla derinliği
    "min_samples_leaf": [1, 2, 4, 8],          # bir yapraktaki en az hasta sayısı
}


def deney(ozellikler, ad):
    print(f"\n===== {ad} ({len(ozellikler)} özellik) =====")
    Xe, Xt = egitim[ozellikler], test[ozellikler]
    arama = GridSearchCV(DecisionTreeClassifier(random_state=RASTGELE), IZGARA, cv=cv, scoring="f1_macro", n_jobs=-1)
    arama.fit(Xe, y_egitim)
    model = arama.best_estimator_
    cvd = cross_validate(model, Xe, y_egitim, cv=cv, scoring=["accuracy", "f1_macro"])
    tahmin = model.predict(Xt)
    km = confusion_matrix(y_test, tahmin, labels=list(SINIF_ADLARI))
    print("En iyi:", arama.best_params_, f"CV doğr.={cvd['test_accuracy'].mean():.4f} ± {cvd['test_accuracy'].std():.4f}")
    print(f"Derinlik={model.get_depth()} Yaprak={model.get_n_leaves()}")
    print(f"Eğitim doğr.: {accuracy_score(y_egitim, model.predict(Xe)):.4f}  Test doğr.: {accuracy_score(y_test, tahmin):.4f}  Test F1: {f1_score(y_test, tahmin, average='macro'):.4f}")
    print(classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), zero_division=0))
    print(km)

    izg = pd.DataFrame(arama.cv_results_)
    izg["derinlik"] = izg["param_max_depth"].map(lambda v: "sinirsiz" if v is None or pd.isna(v) else str(int(v)))
    derinlik_etkisi = izg.groupby("derinlik", sort=False)["mean_test_score"].max().to_dict()
    print("Derinliğe göre en iyi CV F1:", {k: round(v, 4) for k, v in derinlik_etkisi.items()})
    onem = pd.Series(model.feature_importances_, index=ozellikler).sort_values(ascending=False)
    print("Önemli özellikler:\n", onem[onem > 0].round(4))
    return {
        "ad": ad,
        "en_iyi_ayar": {k: v for k, v in arama.best_params_.items()},
        "derinlik": int(model.get_depth()),
        "yaprak_sayisi": int(model.get_n_leaves()),
        "cv_f1_en_iyi": arama.best_score_,
        "cv_dogruluk_ort": cvd["test_accuracy"].mean(),
        "cv_dogruluk_std": cvd["test_accuracy"].std(),
        "egitim_dogruluk": accuracy_score(y_egitim, model.predict(Xe)),
        "test_dogruluk": accuracy_score(y_test, tahmin),
        "test_f1_macro": f1_score(y_test, tahmin, average="macro"),
        "sinif_raporu": classification_report(y_test, tahmin, target_names=list(SINIF_ADLARI.values()), output_dict=True, zero_division=0),
        "karisiklik_matrisi": km.tolist(),
        "yanlislar": [
            {"hasta_no": int(i), "gercek": SINIF_ADLARI[g], "tahmin": SINIF_ADLARI[t]}
            for i, g, t in zip(Xt.index, y_test, tahmin) if g != t
        ],
        "derinlik_etkisi": derinlik_etkisi,
        "ozellik_onemleri": {k: float(v) for k, v in onem[onem > 0].items()},
        "agac_metni": export_text(model, feature_names=ozellikler),
    }, model


tum, model_tum = deney(OZELLIKLER, "Tüm özellikler")
klinik, model_klinik = deney(KLINIK, "Yalnız klinik özellikler")
print("\nAğaç (tüm özellikler):\n", tum["agac_metni"])

with open(CIKTI / "sonuclar.json", "w", encoding="utf-8") as f:
    json.dump({"tum": tum, "klinik": klinik}, f, ensure_ascii=False, indent=2, default=lambda v: None if v is None else float(v))
(CIKTI / "agac_kurallari.txt").write_text(tum["agac_metni"], encoding="utf-8")

# ---------------------------------------------------------------
# Grafikler
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(16, 9))
plot_tree(model_tum, feature_names=OZELLIKLER, class_names=list(SINIF_ADLARI.values()), filled=True, rounded=True, fontsize=8, ax=ax)
fig.tight_layout()
fig.savefig(CIKTI / "karar_agaci.png", dpi=150)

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
ax.set_title("Karar ağacı karışıklık matrisi (test verisi)")
fig.tight_layout()
fig.savefig(CIKTI / "karar_agaci_karisiklik_matrisi.png", dpi=150)
print("\nSonuçlar ve grafikler kaydedildi:", CIKTI)
