#!/usr/bin/env python3
"""Aylık TÜFE değişim oranlarını (TÜİK verisi, TCMB'nin "Tüketici Fiyatları" sayfasından) v1/tufe.json'a yazar.

Fon Defterim "enflasyon anaparanı ne kadar eritti" hesabında kullanır. GitHub Actions her gün çalıştırır;
TÜİK yeni ayı ayın 3'ünde açıklar, yeni ay yoksa dosyaya dokunulmaz. Elle de çalıştırılabilir:
    python3 araclar/tufe_guncelle.py
Yalnızca Python'un kendi kütüphanelerini kullanır. Kullanıcıya ait hiçbir bilgi yoktur.
"""
import datetime, html, json, os, re, sys, urllib.request

KAYNAK = "https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Istatistikler/Enflasyon+Verileri/Tuketici+Fiyatlari"
BASLANGIC = "2024-01"          # bu aydan sonrası tutulur
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = os.path.join(KOK, "v1", "tufe.json")


def indir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "fondefterim-tufe/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", errors="replace")


def coz(sayfa):
    """Tablodaki 'AA-YYYY | yıllık | aylık' satırlarından {YYYY-AA: aylık %} sözlüğü."""
    aylik = {}
    for satir in re.findall(r"<tr[^>]*>(.*?)</tr>", sayfa, re.S):
        hucreler = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip()
                    for h in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", satir, re.S)]
        if len(hucreler) < 3:
            continue
        m = re.fullmatch(r"(\d{1,2})-(\d{4})", hucreler[0])
        if not m:
            continue
        anahtar = f"{m.group(2)}-{int(m.group(1)):02d}"
        try:
            deger = float(hucreler[2].replace(",", "."))
        except ValueError:
            continue
        if anahtar >= BASLANGIC:
            aylik[anahtar] = deger
    return dict(sorted(aylik.items()))


def kontrol(aylik):
    if len(aylik) < 12:
        sys.exit(f"TCMB sayfasından yeterli ay okunamadı ({len(aylik)}); dosyaya dokunulmadı.")
    for k, v in aylik.items():
        if not (-10 < v < 30):
            sys.exit(f"Şüpheli değer {k}: {v}; dosyaya dokunulmadı.")
    # aylar ardışık olmalı
    anahtarlar = list(aylik)
    y, a = map(int, anahtarlar[0].split("-"))
    for k in anahtarlar:
        if k != f"{y}-{a:02d}":
            sys.exit(f"Eksik ay var ({k} beklenmiyordu); dosyaya dokunulmadı.")
        a += 1
        if a == 13:
            y, a = y + 1, 1


def main():
    aylik = coz(indir(KAYNAK))
    kontrol(aylik)
    mevcut = None
    if os.path.exists(CIKTI):
        with open(CIKTI, encoding="utf-8") as f:
            mevcut = json.load(f)
    if mevcut and mevcut.get("aylik") == aylik:
        print("Yeni TÜFE verisi yok.")
        return
    veri = {
        "format": 1,
        "guncel": list(aylik)[-1],
        "updated": datetime.date.today().isoformat(),
        "kaynak": "TÜİK (TCMB Tüketici Fiyatları sayfası)",
        "aylik": aylik,
    }
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"TÜFE güncellendi: {veri['guncel']} ({len(aylik)} ay)")


if __name__ == "__main__":
    main()
