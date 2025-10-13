from zenml import pipeline
from llm_twin.steps.fetch_urls import fetch_urls
from llm_twin.steps.download import download_and_extract
from llm_twin.steps.persist_mongo import persist_to_mongo
from llm_twin.steps.report import report

@pipeline
def crawl_pipeline():
    urls = fetch_urls()
    docs = download_and_extract(urls)
    stats = persist_to_mongo(docs)
    report(stats, docs)
