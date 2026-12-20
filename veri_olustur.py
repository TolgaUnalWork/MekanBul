"""mekanlar_ana.csv -> site/mekanlar.json

Kullanim:
  python3 -I veri_olustur.py --csv ../mekanlar_ana.csv --cikti mekanlar.json

Sitenin okudugu kucuk JSON dosyasini uretir. Ana CSV'ye dokunmaz.
"""
import argparse, csv, json, os, re

OZELLIKLER = [
    ("Kahve", "Kahve"), ("Alkol", "Alkol"), ("Yemek", "Yemek"), ("Tatlı", "Tatlı"),
    ("Atıştırmalık", "Atıştırmalık"), ("Teras", "Teras"), ("Bahçe", "Bahçe"),
    ("Açık alan", "Açık alan"), ("Canlı müzik", "Canlı müzik"),
    ("Rezervasyon", "Rezervasyon"), ("Otopark", "Otopark"),
    ("Vejetaryen ve vegan seçenekler", "Vejetaryen/vegan"),
    ("Doğum günü kutlaması", "Doğum günü"), ("Deniz manzarası", "Deniz manzarası"),
    ("Wi-Fi", "Wi-Fi"), ("Köpek dostu", "Köpek dostu"), ("Çocuğa uygun", "Çocuğa uygun"),
    ("Tekerlekli sandalye girişi", "Tekerlekli sandalye"),
]
# Marmaray durakları (koordinatlar: Wikidata). Yürüme tahmini: kuş uçuşu x 1,3, dakikada 80 m.
MARMARAY = [("Ayrılık Çeşmesi", 41.000187, 29.030125), ("Söğütlüçeşme", 40.991002, 29.037654),
            ("Feneryolu", 40.978836, 29.048639), ("Göztepe", 40.979153, 29.062626), ("Erenköy", 40.971627, 29.076369),
            ("Suadiye", 40.960479, 29.084557), ("Bostancı", 40.954155, 29.094115), ("Küçükyalı", 40.946236, 29.106897),
            ("İdealtepe", 40.937868, 29.114146), ("Süreyya Plajı", 40.926811, 29.124202), ("Maltepe", 40.920609, 29.133580)]


def marmaray(lat, lng):
    if lat is None or lng is None:
        return None
    import math
    best = None
    for ad, a, b in MARMARAY:
        x = math.radians(lng - b) * math.cos(math.radians((lat + a) / 2)); y = math.radians(lat - a)
        m = 6371000 * math.hypot(x, y)
        if best is None or m < best[1]:
            best = (ad, m)
    yurume = best[1] * 1.3
    return {"ad": best[0], "m": int(round(yurume, -1)), "dk": max(1, int(round(yurume / 80)))}


GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def yogunluk(s):
    """'Pzt:0,5,..|Sal:..' -> [[18 sayı] x 7] (06-23); veri yoksa None"""
    d = {}
    for part in (s or "").split("|"):
        if ":" in part:
            g, v = part.split(":", 1)
            try: d[g] = [int(x) for x in v.split(",")]
            except ValueError: pass
    return [d.get(g, []) for g in GUN_KISA] if d else None
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


# --- Date mekânları: Google verisinden kural tabanlı tahmin (yorum okunmaz) ---
HARIC = ["Fast food","Dönerci","Çiğ Köfteci","Tostçu","Büfe","Börekçi","Pideci","Köfteci","Çorbacı","Paket servis","Paket Servis",
         "Pilav","Tavuk","Dürüm","Sakatat","Eve Yemek","Kafeterya","Maç yayını","Bilardo","Hamburger","Kebap","Gece kulübü",
         "Yetişkinlere Yönelik","Mantıcı"]
TATLI_TUR = {"Tatlıcı","Fırın-kafe"}
SIK_ALT = {"Kokteyl bar":2,"Şarap evi":2,"Tapas bar":2,"Bistro":2,"Kaliteli yemek restoranı":2,"İtalyan restoranı":1,"Suşi restoranı":1,
           "Japon restoranı":1,"Balık Restoranı":1,"Deniz mahsülleri restoranı":1,"Akdeniz mutfağı restoranı":1,"Portekiz Restoranı":1,
           "Peru Restoranı":1,"Et Lokantası":1,"Et Yemekleri Restoranı":1,"Yemekli bar":1}
SALAS_ALT = {"Meyhane":2,"Pub":2,"Bar":2,"İrlanda pub'ı":2,"Yemekli birahane":2,"Canlı Müzik Olan Bar":2,"Canlı müzik yapılan mekan":1,
             "Çay bahçesi":2,"Sanat Kafe":2,"Bira Satış Noktası":1,"Nargile Salonu":1}

def fiyat(s):
    n=[int(x.replace(".","")) for x in re.findall(r"\d[\d.]*",s or "")]
    if not n: return None,None
    if "+" in s: return n[0], n[0]*1.5
    return n[0], n[-1]

def date_turu(v):
    """v: veri_olustur.py'nin ürettiği mekân sözlüğü. ('sik'|'salas'|None, [nedenler])"""
    if v["durum"]!="Faal": return None,[]
    if (v["puan"] or 0)<4.3 or v["yorum"]<25: return None,[]
    alt=[a.strip() for a in v["alt"].split(",") if a.strip()]
    if any(h.lower() in v["alt"].lower() for h in HARIC): return None,[]
    if set(v["tur"])<=TATLI_TUR: return None,[]
    ad=v["ad"].lower()
    if any(k in ad for k in ["ocakbaşı","ocakbasi","kebap","kebab","döner","lahmacun","pide","köfte","tavacı","kahvaltı","börek","burger"]): return None,[]
    oz=set(v["oz"]); lo,hi=fiyat(v["fiyat"])
    s,sn,t,tn=0,[],0,[]
    for a in alt:
        if a in SIK_ALT: s+=SIK_ALT[a]; sn.append(a)
        if a in SALAS_ALT: t+=SALAS_ALT[a]; tn.append(a)
    if lo is not None:
        if lo>=1000: s+=2; sn.append("kişi başı "+v["fiyat"])
        elif lo>=600 or hi>=1400: s+=1; sn.append("kişi başı "+v["fiyat"])
        if hi<=800: t+=1; tn.append("uygun fiyat ("+v["fiyat"]+")")
    if "Deniz manzarası" in oz: s+=1; sn.append("deniz manzarası")
    if "Teras" in oz: s+=1; t+=1; sn.append("teras"); tn.append("teras")
    if "Rezervasyon" in oz: s+=1; sn.append("rezervasyon alıyor")
    if "Alkol" in oz: s+=1; t+=1; sn.append("alkol var"); tn.append("alkol var")
    if "Canlı müzik" in oz: t+=1; tn.append("canlı müzik")
    if oz & {"Açık alan","Bahçe"}: t+=1; tn.append("açık alan")
    salas_turu = any(a in SALAS_ALT for a in alt)
    if s>=4 and s>=t: return "sik",sn
    if t>=4 and salas_turu: return "salas",tn
    return None,[]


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
        son = max(son, r.get("Son doğrulama tarihi") or r.get("Son kontrol tarihi", ""))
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
            "dogrulama": r.get("Son doğrulama tarihi") or r.get("Son görülme tarihi") or r.get("Son kontrol tarihi", ""),
            "yog": yogunluk(r.get("Yoğunluk (Google, 06-23)")),
            "mar": marmaray(sayi(r.get("Enlem")), sayi(r.get("Boylam"))),
        })

    for v in out:
        v["date"], v["dateNeden"] = date_turu(v)

    tmp = a.cikti + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"guncelleme": son, "mekanlar": out}, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.cikti)
    print(f"{sum(1 for v in out if v['date']=='sik')} şık, {sum(1 for v in out if v['date']=='salas')} salaş date mekânı; {len(out)} mekân yazıldı -> {a.cikti} (son kontrol {son})")


if __name__ == "__main__":
    main()
