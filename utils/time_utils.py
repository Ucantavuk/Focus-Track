import re

def format_sure(saniye):
    dakika = int(saniye) // 60
    kalan_saniye = int(saniye) % 60
    return f"{dakika} dakika {kalan_saniye} saniye ({saniye:.2f} saniye)"

def get_duration_from_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            match = re.search(r"(\d+\.?\d*)", content)
            if match:
                return float(match.group(1))
    except Exception as e:
        print(f"⚠️ TXT süresi okunamadı: {e}")
    return 0.0