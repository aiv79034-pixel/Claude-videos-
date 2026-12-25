import art
from concurrent.futures import ProcessPoolExecutor
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as e: list(e.map(art.kit, art.KITS)); print(len(art.KITS), "kits")
