# src/llm_twin/steps/download.py
import io, re, time, random
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from urllib.parse import urlparse, urlsplit, urlunsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from PyPDF2 import PdfReader
from zenml import step

# Parser fallback (lxml yoksa html.parser)
try:
    import lxml  # noqa: F401
    HTML_PARSER = "lxml"
except Exception:
    HTML_PARSER = "html.parser"

REQUEST_TIMEOUT = 30
DELAY_RANGE = (0.6, 1.3)
BACKOFF_FACTOR = 0.6
RETRY_STATUS = (429, 500, 502, 503, 504)

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

def canon_url(u: str) -> str:
    parts = urlsplit(u)
    parts = parts._replace(fragment="")
    path = re.sub(r"/{2,}", "/", parts.path)
    parts = parts._replace(path=path)
    return urlunsplit(parts)

def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=5,
        connect=3,
        read=3,
        status_forcelist=list(RETRY_STATUS),
        backoff_factor=BACKOFF_FACTOR,
        allowed_methods=frozenset(["GET", "HEAD", "OPTIONS"]),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    s.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8"})
    return s

def extract_title(soup: BeautifulSoup) -> Optional[str]:
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()
    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)
    return None

def clean_html_text(html: str) -> str:
    soup = BeautifulSoup(html, HTML_PARSER)
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
        tag.decompose()
    pieces = []
    for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = tag.get_text(" ", strip=True)
        if text:
            pieces.append(text)
    text = "\n".join(pieces)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text

def is_pdf_by_head(url: str, session: requests.Session) -> bool:
    if url.lower().endswith(".pdf"):
        return True
    try:
        h = session.head(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        ct = h.headers.get("Content-Type", "")
        return "application/pdf" in ct.lower()
    except Exception:
        return False

def fetch_html(session: requests.Session, url: str) -> Tuple[Optional[str], Dict[str, Any]]:
    meta: Dict[str, Any] = {"status": None, "title": None, "length": 0}
    try:
        r = session.get(url, timeout=REQUEST_TIMEOUT)
        meta["status"] = r.status_code
        r.raise_for_status()
        text = clean_html_text(r.text)
        soup = BeautifulSoup(r.text, HTML_PARSER)
        meta["title"] = extract_title(soup)
        meta["length"] = len(text or "")
        return text, meta
    except Exception as e:
        meta["error"] = str(e)
        return None, meta

def fetch_pdf(session: requests.Session, url: str) -> Tuple[Optional[str], Dict[str, Any]]:
    meta: Dict[str, Any] = {"status": None, "length": 0}
    try:
        r = session.get(url, timeout=REQUEST_TIMEOUT)
        meta["status"] = r.status_code
        r.raise_for_status()
        pdf = PdfReader(io.BytesIO(r.content))
        out = []
        for page in pdf.pages:
            try:
                t = page.extract_text()
                if t:
                    out.append(t)
            except Exception:
                continue
        text = "\n".join(out).strip() if out else None
        meta["length"] = len(text or "")
        return text, meta
    except Exception as e:
        meta["error"] = str(e)
        return None, meta

@step(enable_cache=False)
def download_and_extract(urls: List[str]) -> List[Dict[str, Any]]:
    """URL'leri indirir, HTML/PDF metnini çıkarır ve belge listesi döner."""
    session = make_session()
    docs: List[Dict[str, Any]] = []
    for raw in urls:
        url = canon_url(raw)
        time.sleep(random.uniform(*DELAY_RANGE))
        try:
            if is_pdf_by_head(url, session):
                content, meta = fetch_pdf(session, url)
                src_type = "pdf"
            else:
                content, meta = fetch_html(session, url)
                src_type = "html"

            docs.append({
                "url": url,
                "type": src_type,
                "source": urlparse(url).netloc,
                "content": content,
                "meta": meta,
                "fetched_at": datetime.utcnow().isoformat()
            })
        except Exception as e:
            docs.append({
                "url": url,
                "type": "unknown",
                "source": urlparse(url).netloc,
                "content": None,
                "meta": {"error": str(e)},
                "fetched_at": datetime.utcnow().isoformat()
            })
    return docs
