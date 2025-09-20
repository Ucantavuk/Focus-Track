import os
import time
import subprocess

# Constants
duration_log = os.path.join(os.path.expanduser("~"), "Desktop", "projetoplu", "total_entertainment_duration.log")

# Helper to format duration into hh:mm:ss

def format_sure(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:05.2f}"

# Calculate durations for head tracking, web TXT/JSON and total

def hesapla_toplam_sure() -> float:
    # Placeholder durations; replace with real measurement calls
    head_duration_in_seconds = 12.34
    web_txt_duration = 5.67
    json_duration = 3.21

    total_duration = head_duration_in_seconds + web_txt_duration + json_duration

    print(f"📊 Kamera süresi: {head_duration_in_seconds:.2f}s")
    print(f"📊 Web TXT süresi: {web_txt_duration:.2f}s")
    print(f"📊 Web JSON süresi: {json_duration:.2f}s")
    print(f"🧮 Toplam eğlence süresi: {format_sure(total_duration)}")
    print(f"💡 Hesaplanan toplam saniye: {total_duration:.2f}")  # Yeni ekleme

    return total_duration

# Persist duration to file
def save_duration_to_file(duration: float):
    try:
        print(f"💾 Kaydedilecek süre: {duration:.2f}s")  # Yeni ekleme
        with open(duration_log, "w") as f:
            f.write(str(duration))
        print(f"✅ Süre başarıyla kaydedildi: {duration_log}")
    except Exception as e:
        print(f"❌ Süre kaydedilemedi: {e}")

# Tracker class encapsulating read/write and lifecycle
class Tracker:
    def __init__(self):
        self.processes = []
        self.timer = None  # Replace with actual timer object if needed

    def get_latest_duration(self) -> float:
        try:
            print(f"🔍 Okunacak dosya: {duration_log}")
            if os.path.exists(duration_log):
                with open(duration_log, "r") as f:
                    content = f.read().strip()
                    print(f"📄 Dosya içeriği: '{content}'")
                    if content:
                        return float(content)
                print("ℹ️ Dosya içeriği boş veya dönüştürülemez")
            else:
                print("❌ Dosya bulunamadı")
            return 0.0
        except Exception as e:
            print(f"❌ Süre okunamadı: {e}")
            return 0.0

    def stop_tracking(self):
        try:
            if self.timer:
                self.timer.stop()
            for proc in self.processes:
                proc.terminate()

            print("⏳ Süreçlerin sonlanması bekleniyor...")
            time.sleep(3)

            self.processes.clear()
            total_seconds = self.get_latest_duration()
            self.show_duration(total_seconds)
        except Exception as e:
            print(f"❌ Stop tracking hatası: {e}")

    def show_duration(self, seconds: float):
        print(f"📈 Geçen toplam süre: {format_sure(seconds)}")

# Cleanup standalone processes and save duration
def cleanup_and_save(processes: list):
    print("\n🧹 Süreçler sonlandırılıyor ve süre hesaplanıyor...")
    for p in processes:
        if p and p.poll() is None:
            p.terminate()
            print(f"⏳ {p.pid} numaralı süreç sonlandırılıyor...")
            time.sleep(1)
            if p.poll() is None:
                p.kill()
                print(f"⛔ {p.pid} numaralı süreç zorla sonlandırıldı")

    time.sleep(2)

    total = hesapla_toplam_sure()
    save_duration_to_file(total)
    print(f"💾 Toplam eğlence süresi kaydedildi: {total:.2f}s")

# Test block
if __name__ == "__main__":
    # Örnek süreç başlatma
    tracker = Tracker()
    # tracker.processes.append(subprocess.Popen(["ping", "-n", "5", "127.0.0.1"]))

    # Basit test: süre hesapla ve kaydet
    test_duration = hesapla_toplam_sure()
    save_duration_to_file(test_duration)
    print(f"Test sonucu: {test_duration:.2f}s")
