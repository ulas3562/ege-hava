"""Ege'deki 8 il için günlük hava durumu RSS akışı üretir. Veri: MET Norway."""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ILLER = {
    "İzmir": ("izmir", 38.42, 27.14), "Aydın": ("aydin", 37.85, 27.84),
    "Muğla": ("mugla", 37.22, 28.36), "Denizli": ("denizli", 37.78, 29.09),
    "Manisa": ("manisa", 38.61, 27.43), "Uşak": ("usak", 38.68, 29.41),
    "Kütahya": ("kutahya", 39.42, 29.98), "Afyonkarahisar": ("afyon", 38.76, 30.54),
}
SITE = os.environ["PAGES_URL"].rstrip("/")
TR = timezone(timedelta(hours=3))
AYLAR = ("Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos "
         "Eylül Ekim Kasım Aralık").split()


def veri_al(lat, lon):
    url = ("https://api.met.no/weatherapi/locationforecast/2.0/compact"
           f"?lat={lat}&lon={lon}")
    istek = urllib.request.Request(url, headers={"User-Agent": f"ege-hava/1.0 {SITE}"})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        return json.load(yanit)["properties"]["timeseries"]


def haber(il, lat, lon, simdi):
    sicaklik, ruzgar, yagis = [], [], 0.0
    for an in veri_al(lat, lon):
        zaman = datetime.fromisoformat(an["time"].replace("Z", "+00:00")).astimezone(TR)
        if zaman.date() != simdi.date():
            continue
        veri = an["data"]
        sicaklik.append(veri["instant"]["details"]["air_temperature"])
        ruzgar.append(veri["instant"]["details"]["wind_speed"] * 3.6)
        yagis += veri.get("next_1_hours", {}).get("details", {}).get("precipitation_amount", 0)
    if len(sicaklik) < 12:
        raise ValueError("eksik veri")

    tarih = f"{simdi.day} {AYLAR[simdi.month - 1]} {simdi.year}"
    baslik = f"{il} hava durumu: {tarih}"
    yagis_cumlesi = (f"Gün içinde toplam {yagis:.1f} mm yağış bekleniyor.".replace(".", ",", 1)
                     if yagis >= 0.2 else "Gün içinde kayda değer yağış beklenmiyor.")
    paragraflar = [
        f"{il} il merkezinde {tarih} günü sıcaklığın {round(min(sicaklik))} ile "
        f"{round(max(sicaklik))} derece arasında olması bekleniyor.",
        yagis_cumlesi,
        f"Rüzgârın en yüksek hızının saatte yaklaşık {round(max(ruzgar))} kilometre olacağı tahmin ediliyor.",
        "Veri kaynağı: MET Norway (CC BY 4.0).",
    ]
    return baslik, "".join(f"<p>{p}</p>" for p in paragraflar)


def main():
    simdi = datetime.now(TR)
    klasor = Path("public")
    klasor.mkdir(exist_ok=True)
    ogeler = []
    for il, (kod, lat, lon) in ILLER.items():
        try:
            baslik, govde = haber(il, lat, lon, simdi)
        except Exception as hata:  # veri yoksa o ilin haberi yayınlanmaz
            print("Atlandı:", il, hata)
            continue
        ad = f"{kod}-{simdi:%Y-%m-%d}.html"
        (klasor / ad).write_text(
            f'<!doctype html><meta charset="utf-8"><title>{baslik}</title>'
            f"<h1>{baslik}</h1><article>{govde}</article>", encoding="utf-8")
        link = f"{SITE}/{ad}"
        ogeler.append(
            f"<item><title>{escape(baslik)}</title><link>{link}</link>"
            f"<guid>{link}</guid><pubDate>{format_datetime(simdi)}</pubDate>"
            f"<description>{escape(govde)}</description></item>")
    if not ogeler:
        raise SystemExit("Hiçbir il için veri alınamadı.")
    (klasor / "rss.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>Ege Hava Durumu</title><link>{SITE}</link>"
        "<description>Günlük il il hava durumu</description>"
        + "".join(ogeler) + "</channel></rss>", encoding="utf-8")
    print(len(ogeler), "haber hazırlandı.")


if __name__ == "__main__":
    main()
