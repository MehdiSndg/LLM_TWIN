from typing import List
from zenml import step

@step
def fetch_urls() -> List[str]:
    return [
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
