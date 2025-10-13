from zenml import step

@step
def echo_urls(urls: list[str]) -> None:
    print(f"[echo_urls] URL sayısı: {len(urls)}")
    if urls[:3]:
        print("[echo_urls] İlk 3 URL:")
        for u in urls[:3]:
            print(" -", u)
