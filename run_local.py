from llm_twin.pipelines.crawl_pipeline import crawl_pipeline

if __name__ == "__main__":
    # Sadece FONKSİYONU ÇAĞIR
    run = crawl_pipeline()   # bu bir PipelineRunResponse döndürür (veya schedule ise None)

    # İsteğe bağlı: run bilgisi yazdır
    if run:
        print("Run ID:", run.id)
    else:
        print("Pipeline scheduled veya orchestrator arka planda çalıştırıyor.")
