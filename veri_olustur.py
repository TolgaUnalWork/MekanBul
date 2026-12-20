"""mekanlar_ana.csv -> site/mekanlar.json

Kullanim:
  python3 -I veri_olustur.py --csv ../mekanlar_ana.csv --cikti mekanlar.json

Sitenin okudugu kucuk JSON dosyasini uretir. Ana CSV'ye dokunmaz.
"""
import argparse, csv, json, os

OZELLIKLER = [
    ("Kahve", "Kahve"), ("Alkol", "Alkol"), ("Yemek", "Yemek"), ("Tatlı", "Tatlı"),
    ("Atıştırmalık", "Atıştırmalık"), ("Teras", "Teras"), ("Bahçe", "Bahçe"),
    ("Açık alan", "Açık alan"), ("Canlı müzik", "Canlı müzik"),
    ("Rezervasyon", "Rezervasyon"), ("Otopark", "Otopark"),
    ("Vejetaryen ve vegan seçenekler", "Vejetaryen/vegan"),
    ("Doğum günü kutlaması", "Doğum günü"), ("Deniz manzarası", "Deniz manzarası"),
]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def sayi(s):
    s = (s or "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--cikti", required=True)
    a = p.parse_args()

    with open(a.csv, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter=";"))

    out, son = [], ""
    for r in rows:
        if r.get("Kalıcı kapalı mı") == "Evet":
            durum = "Kalıcı kapalı"
        else:
            durum = r.get("İşletme durumu", "")
        son = max(son, r.get("Son kontrol tarihi", ""))
        rv = sayi(r.get("Değerlendirme sayısı"))
        out.append({
            "id": r["Google Place ID"],
            "ad": r["Mekân adı"],
            "bolge": r["Bölge"],
            "mahalle": r.get("Mahalle (Google)", ""),
            "adres": r.get("Açık adres", ""),
            "tur": [t.strip() for t in r.get("Mekân türü", "").split(",") if t.strip()],
            "alt": r.get("Alt türler (Google kategorileri)", ""),
            "tel": r.get("Telefon", ""),
            "web": r.get("Web sitesi", ""),
            "puan": sayi(r.get("Google puanı")),
            "yorum": int(rv) if rv is not None else 0,
            "saat": [r.get("Saat - " + g, "") for g in GUNLER],
            "fiyat": r.get("Fiyat seviyesi (kişi başı, Google)", ""),
            "oz": [k for col, k in OZELLIKLER if r.get(col) == "Var"],
            "rezYok": r.get("Rezervasyon") == "Yok",
            "otopark": r.get("Otopark detayı (Google)", ""),
            "durum": durum,
            "lat": sayi(r.get("Enlem")),
            "lng": sayi(r.get("Boylam")),
            "not": r.get("Notlar", ""),
            "ilk": r.get("İlk görülme tarihi", ""),
            "gorundu": r.get("Son taramada görüldü", "") != "Hayır",
        })

    tmp = a.cikti + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"guncelleme": son, "mekanlar": out}, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.cikti)
    print(f"{len(out)} mekân yazıldı -> {a.cikti} (son kontrol {son})")


if __name__ == "__main__":
    main()
