from typing import Dict, List, Any
from zenml import step

@step(enable_cache=False)
def report(persist_stats: Dict[str, int], docs: List[Dict[str, Any]]) -> None:
    total = len(docs)
    empty = sum(1 for d in docs if not d.get("content"))
    print("\n=== RUN SUMMARY ===")
    print(f"Total docs:      {total}")
    print(f"Inserted:        {persist_stats.get('inserted', 0)}")
    print(f"Updated:         {persist_stats.get('updated', 0)}")
    print(f"Failed (mongo):  {persist_stats.get('failed', 0)}")
    print(f"Empty content:   {empty}")
    if empty:
        print("Examples with empty content:")
        for d in [d for d in docs if not d.get("content")][:3]:
            print(" -", d["url"], "| meta:", d.get("meta", {}))
    print("===================\n")
