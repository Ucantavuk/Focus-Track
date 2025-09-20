import threading
import time
import subprocess
import signal
from tracking_launcher import run_tracking, hesapla_toplam_sure, PYTHON_PATH
from ollama_coach import OllamaVerimlilikKocu
from utils.time_utils import format_sure


def cleanup(web_tracker, web_dataprep):
    print("🧹 Temizlik yapılıyor...")
    if web_tracker:
        web_tracker.terminate()
    if web_dataprep:
        web_dataprep.terminate()


def kullanici_arayuz(web_tracker, web_dataprep):
    """Ana kullanıcı etkileşimi"""
    print("\n" + "=" * 50)
    print("🤖 Ollama Destekli Verimlilik Asistanı")
    print("=" * 50)
    print("\nKomutlar:")
    print("- plan: Kişiselleştirilmiş çalışma planı oluştur")
    print("- rapor: Son analiz verilerini göster")
    print("- sure: Toplam eğlence süresini göster")
    print("- cikis: Programı kapat")

    coach = OllamaVerimlilikKocu()

    while True:
        komut = input("\n> ").lower().strip()

        if komut == "plan":
            print("\n🔍 Verileriniz analiz ediliyor... (10-30 saniye sürebilir)")
            plan = coach.plan_olustur()
            print("\n" + "=" * 50)
            print("🌟 KİŞİSEL VERİMLİLİK PLANINIZ")
            print("=" * 50)
            print(plan)

        elif komut == "rapor":
            saat, dakika, eglence = coach.verileri_oku()
            print(f"\n📊 Son Analiz:")
            print(f"- Toplam Odak Süresi: {saat} saat {dakika} dakika")
            print(f"- Dikkat Dağılma Süresi: {int(eglence // 60)} dakika")

        elif komut == "sure":
            total_duration = hesapla_toplam_sure()
            print(f"\n⏱️ Toplam Eğlence Süresi: {format_sure(total_duration)}")

        elif komut == "cikis":
            print("Çıkış yapılıyor...")
            cleanup(web_tracker, web_dataprep)
            break

        else:
            print("Geçersiz komut. 'plan', 'rapor', 'sure' veya 'cikis' yazın")


if __name__ == "__main__":
    # Takip sistemlerini başlat
    web_tracker, web_dataprep = run_tracking()

    # Kullanıcı arayüzünü başlat
    kullanici_arayuz(web_tracker, web_dataprep)