# LLM_TWIN — Crawler → ZenML Pipeline → MongoDB

ZenML ile adımlara ayrılmış (fetch → download/extract → persist) bir metin toplama hattı.
Tek-dosya sürüm için bkz. `legacy/crawler_standalone.py`.

## Stack
- **ZenML 0.90 (local stack)**: pipeline orkestrasyonu
- **MongoDB (Docker)**: kalıcı depolama
- **Python 3.11 (Conda)**

## Hızlı Başlangıç
```bash
# 1) Ortam
conda create -n llm_twin python=3.11 -y
conda activate llm_twin
pip install -r requirements.txt
zenml init  # .zen/ lokal ayar, commit etmeyin

# 2) MongoDB (Docker)
docker run -d --name mongo -p 27017:27017 mongo:7
# sağlık
docker exec -it mongo mongosh --eval 'db.adminCommand("ping")'

# 3) Pipeline çalıştır
python run_local.py
