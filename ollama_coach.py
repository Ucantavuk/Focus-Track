# koc.py

import json
import os
from pathlib import Path
from datetime import datetime
import ollama


class OllamaVerimlilikKocu:
    def __init__(self, model="llama3.1:latest"):
        self.model = model
        self.system_prompt = """
        Sen bir verimlilik koçusun. Kullanıcının çalışma verilerini analiz edip 
        kişiselleştirilmiş plan oluşturacaksın. Yanıtlarını Türkçe ve markdown formatında ver.
        """

    def verileri_oku(self):
        """JSON verilerini okur ve çalışma/eğlence sürelerini hesaplar"""
        base = Path("C:/Users/user/Desktop/projetoplu")
        head_json = base / "web_tracking" / "sonuc.json"
        activities_json = base / "activities.json"

        print("activities.json var mı?", activities_json.exists(), activities_json.resolve())

        # Kamera (head) verisini oku
        raw_head = json.loads(head_json.read_text(encoding="utf-8"))
        if isinstance(raw_head, list):
            head_duration = sum(float(item.get("head_duration", 0)) for item in raw_head)
        elif isinstance(raw_head, dict):
            head_duration = float(raw_head.get("head_duration", 0))
        else:
            head_duration = 0
        print(f"Kamera verisi süresi (head_duration): {head_duration} saniye")

        # Web aktivitelerini oku
        raw_act = json.loads(activities_json.read_text(encoding="utf-8"))
        if isinstance(raw_act, dict) and "activities" in raw_act:
            activities = raw_act["activities"]
        elif isinstance(raw_act, list):
            activities = raw_act
        else:
            activities = []
            print("activities.json formatı tanınmadı!")

        calisma_saniye = 0
        eglence_saniye = head_duration  # Kamera verisi eğlence süresine dahil ediliyor

        for act in activities:
            label = act.get("label", "")
            for entry in act.get("time_entries", []):
                try:
                    bas = datetime.strptime(entry["start_time"], "%Y-%m-%d %H:%M:%S")
                    bts = datetime.strptime(entry["end_time"], "%Y-%m-%d %H:%M:%S")
                    sure = (bts - bas).total_seconds()
                    if label == "Çalışma":
                        calisma_saniye += sure
                    else:
                        eglence_saniye += sure
                except Exception as e:
                    print(f"Zaman işlem hatası: {e} (entry: {entry})")

        # Saniyeyi saat-dakika formatına çevir
        cal_saat = int(calisma_saniye // 3600)
        cal_dakika = int((calisma_saniye % 3600) // 60)

        # Sonuçları yazdır
        print(f"\n📊 Hesaplanan Süreler:")
        print(f"Toplam Çalışma Süresi: {cal_saat} saat {cal_dakika} dakika ({calisma_saniye} saniye)")
        print(f"Toplam Eğlence Süresi: {int(eglence_saniye // 3600)} saat {int((eglence_saniye % 3600) // 60)} dakika ({eglence_saniye} saniye)")
        print(f"Toplam Süre (Çalışma + Eğlence): {int((calisma_saniye + eglence_saniye) // 3600)} saat {int(((calisma_saniye + eglence_saniye) % 3600) // 60)} dakika")

        return cal_saat, cal_dakika, eglence_saniye

    def plan_olustur(self):
        """Ollama kullanarak kişiselleştirilmiş plan oluşturur"""
        saat, dakika, eglence = self.verileri_oku()

        user_prompt = f"""
        Kullanıcının son çalışma verileri:
        - Toplam odaklı çalışma: {saat} saat {dakika} dakika
        - Toplam dikkat dağılma süresi: {int(eglence // 60)} dakika

        İstenenler:
        1. 3 maddede verimlilik analizi
        2. Günlere göre haftalık çalışma planı (Pzt-Cuma)
        3. 5 pratik odak artırma tekniği
        4. Çıktıyı markdown formatında hazırla
        """

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={"temperature": 0.7}
            )
            return response['message']['content']
        except Exception as e:
            return f"⚠️ Ollama hatası: {e}\nLütfen Ollama servisinin çalıştığından emin olun."


if __name__ == "__main__":
    koc = OllamaVerimlilikKocu()

    # Verileri oku testi
    saat, dakika, eglence = koc.verileri_oku()
    print(f"\n📊 Okunan veriler:\n- Çalışma: {saat} saat {dakika} dakika\n- Eğlence: {int(eglence)} saniye")

    # Plan oluşturma testi
    print("\n📝 Plan oluşturuluyor, lütfen bekleyin...")
    plan = koc.plan_olustur()
    print("\n✅ Oluşturulan Plan:\n")
    print(plan)
