"""Günlük altın ve döviz haberi (RSS). Kur: TCMB, ons altın: MetalCharts."""
import json
import os
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

SITE = os.environ["PAGES_URL"].rstrip("/")
TR = timezone(timedelta(hours=3))


def indir(url, basliklar=None):
    istek = urllib.request.Request(
        url, headers={"User-Agent": f"ekonomi-rss/1.0 {SITE}", **(basliklar or {})})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        return yanit.read()


def tl(sayi):
    return f"{sayi:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    simdi = datetime.now(TR)
    kurlar = ET.fromstring(indir("https://www.tcmb.gov.tr/kurlar/today.xml"))
    kur = {kod: float(kurlar.find(f"Currency[@CurrencyCode='{kod}']/ForexSelling").text)
           for kod in ("USD", "EUR")}
    fiyatlar = json.loads(indir("https://api.metalcharts.org/v1/prices",
                                {"Authorization": f"Bearer {os.environ['METAL_KEY']}"}))
    ons = float(fiyatlar["data"]["XAU"]["price"])
    gram = ons / 31.1034768 * kur["USD"]

    baslik = f"Altın, dolar ve euro ne kadar? {simdi:%d.%m.%Y}"
    govde = (
        f"<p>{kurlar.get('Tarih')} tarihli Merkez Bankası döviz satış kuruna göre "
        f"<strong>dolar {tl(kur['USD'])} TL</strong>, "
        f"<strong>euro {tl(kur['EUR'])} TL</strong>.</p>"
        f"<p>Haberin hazırlandığı saatte ({simdi:%H.%M}) altının onsu "
        f"<strong>{tl(ons)} dolar</strong> seviyesinde. Bu fiyat ve dolar kuruyla "
        f"hesaplanan has altının gramı <strong>{tl(gram)} TL</strong>.</p>"
        "<p>Gram altın değeri hesaplamadır; kuyumcu ve serbest piyasa fiyatları "
        "farklı olabilir. Yatırım tavsiyesi değildir.</p>"
        '<p><em>Kaynak: TCMB, <a href="https://metalcharts.org">MetalCharts</a></em></p>')

    klasor = Path("public")
    klasor.mkdir(exist_ok=True)
    img = ek = ""
    resim = Path("ekonomi.jpg")
    if resim.exists():
        shutil.copy(resim, klasor / resim.name)
        adres = f"{SITE}/{resim.name}"
        img = f'<p><img src="{adres}" alt="Altın ve döviz"></p>'
        ek = f'<enclosure url="{adres}" type="image/jpeg" length="{resim.stat().st_size}"/>'
    ad = f"ekonomi-{simdi:%Y-%m-%d}.html"
    (klasor / ad).write_text(
        f'<!doctype html><meta charset="utf-8"><title>{baslik}</title>'
        f"<h1>{baslik}</h1><article>{img}{govde}</article>", encoding="utf-8")
    link = f"{SITE}/{ad}"
    (klasor / "ekonomi.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>Altın ve Döviz</title><link>{SITE}</link><description>Günlük ekonomi</description>"
        f"<item><title>{escape(baslik)}</title><link>{link}</link><guid>{link}</guid>"
        f"<pubDate>{format_datetime(simdi)}</pubDate>"
        f"<description>{escape(govde)}</description>{ek}</item></channel></rss>",
        encoding="utf-8")
    print("Ekonomi haberi hazır:", baslik)


if __name__ == "__main__":
    main()
