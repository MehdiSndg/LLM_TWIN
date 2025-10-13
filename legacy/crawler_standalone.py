# crawler.py
import io
import re
import time
import random
import logging
from datetime import datetime
from urllib.parse import urlparse, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from PyPDF2 import PdfReader
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from pymongo import MongoClient, errors as mongo_errors

# ===============================
# 0) Ayarlar
# ===============================
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "celal_sengor_db"
COLL_NAME = "custom_sources"

REQUEST_TIMEOUT = 30  # saniye
DELAY_RANGE = (0.6, 1.3)  # istekler arası nazik gecikme
BACKOFF_FACTOR = 0.6
RETRY_TOTAL = 5
RETRY_STATUS = (429, 500, 502, 503, 504)

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

START_URLS = [
    "https://tr.wikipedia.org/wiki/Cel%C3%A2l_%C5%9Eeng%C3%B6r",
    "https://tr.wikiquote.org/wiki/Cel%C3%A2l_%C5%9Eeng%C3%B6r",
    "https://www.indyturk.com/node/706971/r%C3%B6portaj/profes%C3%B6r-celal-%C5%9Feng%C3%B6r-marmara-depremi-sadece-i%CC%87stanbul%E2%80%99u-de%C4%9Fil-tekirda%C4%9F-bursa",
    "https://kisadalga.net/yazar/celal-sengor-suursuz-bir-ozguvenin-disavurumu_15137",
    "https://www.webtekno.com/celal-sengor-roportaj-h158033.html",
    "https://indigodergisi.com/2017/02/celal-sengor-jeolojiye-dogru/",
    "https://ia903402.us.archive.org/29/items/worksofcelal-sengor-in-turkish-language/Aptal%C4%B1%20Tan%C4%B1mak%20-%20Celal%20%C5%9Eeng%C3%B6r.pdf",
    "https://dn790008.ca.archive.org/0/items/A.M.CelalengrDahiDiktatrKaKitap2015/A.%20M.%20Celal%20%C5%9Eeng%C3%B6r%20-%20Dahi%20Diktat%C3%B6r%20-%20Ka%20Kitap%20-%202015.pdf",
    "https://ia803402.us.archive.org/29/items/worksofcelal-sengor-in-turkish-language/Newton%20Neden%20T%C3%BCrk%20De%C4%9Fildi_.pdf",
    "https://ia803402.us.archive.org/29/items/worksofcelal-sengor-in-turkish-language/Bilgiyle%20Sohpet%20-%20Celal%20%C5%9Eeng%C3%B6r-T%C3%BCrk%C3%A7e.pdf",
    "https://ia803402.us.archive.org/29/items/worksofcelal-sengor-in-turkish-language/Hasan_Ali_Yucel_ve_Turk_Aydinlanmasi-A.M.Celal_Shengor-2001.pdf",
    "https://kampussozluk.com/Public/front/PDFDosyalar/173055857333.pdf",
    "https://www.haberturk.com/htyazar/celal-sengor-2466",
]

# ===============================
# logging
# ===============================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("crawler")


# ===============================
# yardımcılar
# ===============================
def canon_url(u: str) -> str:
    """Fragment'i temizle, gereksiz slashları normalize et."""
    parts = urlsplit(u)
    # Fragmanı at
    parts = parts._replace(fragment="")
    # normalize path: // -> /
    path = re.sub(r"/{2,}", "/", parts.path)
    parts = parts._replace(path=path)
    return urlunsplit(parts)


def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=RETRY_TOTAL,
        connect=3,
        read=3,
        status=len(RETRY_STATUS),
        status_forcelist=list(RETRY_STATUS),
        allowed_methods=frozenset(["GET", "HEAD", "OPTIONS"]),
        backoff_factor=BACKOFF_FACTOR,
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    s.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8"})
    return s


def extract_title(soup: BeautifulSoup) -> str | None:
    # <title>
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    # og:title
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()
    # h1 fallback
    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)
    return None


def clean_html_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")  # lxml parser
    # gereksiz blokları çıkar
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
        tag.decompose()
    # metni topla
    pieces = []
    for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = tag.get_text(" ", strip=True)
        if text:
            pieces.append(text)
    text = "\n".join(pieces)
    # boşlukları sadeleştir
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def extract_text_from_html(session: requests.Session, url: str) -> tuple[str | None, dict]:
    t0 = time.perf_counter()
    meta = {"http_status": None, "duration_s": None, "title": None, "content_length": None}
    try:
        r = session.get(url, timeout=REQUEST_TIMEOUT)
        meta["http_status"] = r.status_code
        r.raise_for_status()
        text = clean_html_text(r.text)
        soup = BeautifulSoup(r.text, "lxml")
        meta["title"] = extract_title(soup)
        meta["content_length"] = len(text) if text else 0
        return text, meta
    except Exception as e:
        logger.warning(f"HTML çekilemedi: {url} | {e}")
        return None, meta
    finally:
        meta["duration_s"] = round(time.perf_counter() - t0, 3)


def extract_text_from_pdf(session: requests.Session, url: str) -> tuple[str | None, dict]:
    t0 = time.perf_counter()
    meta = {"http_status": None, "duration_s": None, "title": None, "content_length": None}
    try:
        r = session.get(url, timeout=REQUEST_TIMEOUT)
        meta["http_status"] = r.status_code
        r.raise_for_status()
        pdf = PdfReader(io.BytesIO(r.content))
        out = []
        for page in pdf.pages:
            try:
                txt = page.extract_text()
                if txt:
                    out.append(txt)
            except Exception:
                # sayfa bazında hatayı yut
                continue
        text = "\n".join(out).strip() if out else None
        meta["content_length"] = len(text) if text else 0
        return text, meta
    except Exception as e:
        logger.warning(f"PDF okunamadı: {url} | {e}")
        return None, meta
    finally:
        meta["duration_s"] = round(time.perf_counter() - t0, 3)


def looks_like_pdf(url: str, session: requests.Session) -> bool:
    if url.lower().endswith(".pdf"):
        return True
    # Başlıkları tarayıp content-type ipucu almak için HEAD deneyelim (fail ederse GET ile yakalarız)
    try:
        h = session.head(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        ct = h.headers.get("Content-Type", "")
        return "application/pdf" in ct.lower()
    except Exception:
        return False


def ensure_indexes(coll):
    try:
        coll.create_index({"url": 1}, unique=True)
    except mongo_errors.PyMongoError as e:
        logger.warning(f"Index oluşturulamadı (devam ediyorum): {e}")


def upsert_doc(coll, *, url: str, source_type: str, content: str, meta: dict):
    now = datetime.utcnow()
    doc = {
        "url": url,
        "type": source_type,
        "source": urlparse(url).netloc,
        "content": content,
        "fetched_at": now,
        "meta": meta,
    }
    coll.update_one(
        {"url": url},
        {
            "$set": doc,
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )


def crawl_haberturk_collection(session: requests.Session, main_url: str, coll):
    """Habertürk yazar sayfasındaki 'Devamı/DEVAMI' linklerini bul ve kaydet."""
    logger.info(f"HBTR ana sayfa işleniyor: {main_url}")
    html_text, meta = extract_text_from_html(session, main_url)
    if html_text is None:
        return

    # Orijinal HTML'i tekrar parse ederek linkleri çıkar (temizlenmiş metinden değil)
    try:
        r = session.get(main_url, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
    except Exception as e:
        logger.warning(f"HBTR sayfa alınamadı: {e}")
        return

    article_links = []
    # 'DEVAMI', 'Devamı', 'devamı', 'Devami' ... gibi varyasyonları yakala
    for a in soup.find_all("a"):
        txt = (a.get_text() or "").strip()
        if re.search(r"\bdevam[ıi]\b", txt, flags=re.IGNORECASE):
            href = a.get("href")
            if not href:
                continue
            if href.startswith("http"):
                article_links.append(canon_url(href))
            else:
                article_links.append(canon_url("https://www.haberturk.com" + href))

    article_links = list(dict.fromkeys(article_links))  # uniq
    logger.info(f"Habertürk makale linkleri bulundu: {len(article_links)} adet")

    for link in article_links:
        time.sleep(random.uniform(*DELAY_RANGE))
        text, m = extract_text_from_html(session, link)
        if text:
            upsert_doc(coll, url=link, source_type="html", content=text, meta=m)
            logger.info(f"✅ HBTR kaydedildi: {link} | len={len(text)}")
        else:
            logger.warning(f"❌ HBTR alınamadı: {link}")


def run():
    session = make_session()
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    coll = db[COLL_NAME]
    ensure_indexes(coll)

    total_ok = 0
    total_fail = 0

    for raw_url in START_URLS:
        url = canon_url(raw_url)
        logger.info(f"🌍 İşleniyor: {url}")

        # Özel durum: Habertürk yazar sayfası
        if "haberturk.com/htyazar/celal-sengor" in url:
            crawl_haberturk_collection(session, url, coll)
            continue

        try:
            time.sleep(random.uniform(*DELAY_RANGE))
            if looks_like_pdf(url, session):
                content, meta = extract_text_from_pdf(session, url)
                src_type = "pdf"
            else:
                content, meta = extract_text_from_html(session, url)
                src_type = "html"

            if content:
                upsert_doc(coll, url=url, source_type=src_type, content=content, meta=meta)
                total_ok += 1
                logger.info(f"✅ Kaydedildi: {url} | type={src_type} | len={len(content)}")
            else:
                total_fail += 1
                logger.warning(f"❌ Veri alınamadı: {url}")

        except KeyboardInterrupt:
            logger.warning("Kullanıcı tarafından durduruldu.")
            break
        except Exception as e:
            total_fail += 1
            logger.exception(f"Beklenmeyen hata: {url} | {e}")

    logger.info(f"🎯 Bitti. OK={total_ok}, FAIL={total_fail}")


if __name__ == "__main__":
    run()
    