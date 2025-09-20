import sys
import subprocess
import sqlite3
import os
import json
import time
from datetime import datetime
from pathlib import Path
import ollama
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QLabel, QMessageBox,
    QStackedWidget, QLineEdit, QHBoxLayout, QSystemTrayIcon, QMenu,
    QSpinBox, QDialog, QStyle, QAction, QTextEdit
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import multiprocessing
import cv2

# Veritabanı dosyası
DB_FILE = "focus_data.db"


# ------------------------------ #
#    KAMERA TAKİP KODU (OpenCV ile)
# ------------------------------ #
def head_pose_project(shared_time):
    print("Basit kamera takip başlatıldı...")
    # Yüz algılama için Haar Cascade yükle
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("Hata: Yüz sınıflandırıcı yüklenemedi!")
        return

    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces) == 0:  # Eğer yüz algılanmazsa ekran dışı süre başlasın
            if shared_time.value == 0:
                shared_time.value = time.time()
        else:
            if shared_time.value != 0:
                shared_time.value = 0  # Ekrana bakınca süre sıfırlanır

        # Ekran dışı süreyi yazdır
        if shared_time.value != 0:
            print(f"[Kamera Takip] Ekran dışı süre: {time.time() - shared_time.value:.2f} saniye")

        # Yüzleri işaretle
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

        cv2.imshow("Kamera Takip", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


# ------------------------------ #
#    DİKKAT TAKİP KODU (OpenCV ile)
# ------------------------------ #
def dikkat_takip(shared_time):
    print("Dikkat takip başlatıldı (OpenCV Yüz Algılama)...")
    # Yüz algılama için Haar Cascade yükle
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("Hata: Yüz sınıflandırıcı yüklenemedi!")
        return

    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces) > 0:
            # İlk yüzü al
            x, y, w, h = faces[0]
            face_center = (x + w//2, y + h//2)
            frame_center_x = frame.shape[1] // 2

            # Yüz merkezi ile ekran merkezi arasındaki yatay fark
            diff_x = abs(face_center[0] - frame_center_x)
            # Eğer fark belirli bir eşik değerini aşarsa (örneğin 100 piksel) kafa dışarıda say
            is_head_outside = diff_x > 100

            if is_head_outside and shared_time.value == 0:
                shared_time.value = time.time()
            elif not is_head_outside:
                shared_time.value = 0

        if shared_time.value != 0:
            print(f"[Dikkat Takip] Ekran dışı süre: {time.time() - shared_time.value:.2f} saniye")

        # Yüzleri işaretle ve merkezi çiz
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            cv2.circle(frame, (x + w//2, y + h//2), 5, (0, 255, 0), -1)
        cv2.circle(frame, (frame_center_x, frame.shape[0]//2), 5, (0, 0, 255), -1)

        cv2.imshow("Dikkat Takip", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


# Ollama Verimlilik Koçu Sınıfı (Güncellenmiş)
class OllamaVerimlilikKocu:
    def __init__(self, model="llama3.1:latest"):
        self.model = model
        self.system_prompt = """
        Sen bir verimlilik koçusun. Kullanıcının çalışma verilerini analiz edip 
        kişiselleştirilmiş plan oluşturacaksın. Yanıtlarını Türkçe ve markdown formatında ver.
        """

    def verileri_oku(self):
        """JSON verilerini okur ve çalışma/eğlence sürelerini hesaplar"""
        json_path = r"C:\Users\user\Desktop\projetoplu\sonuc.json"

        calisma_saniye = 0
        eglence_saniye = 0

        try:
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    veriler = json.load(f)

                # JSON verisini işleme
                for item in veriler:
                    if "name" in item and "label" in item and "time_entries" in item:
                        for entry in item.get("time_entries", []):
                            try:
                                bas = datetime.strptime(entry["start_time"], "%Y-%m-%d %H:%M:%S")
                                bts = datetime.strptime(entry["end_time"], "%Y-%m-%d %H:%M:%S")
                                sure = (bts - bas).total_seconds()

                                if item["label"] == "Çalışma":
                                    calisma_saniye += sure
                                else:
                                    eglence_saniye += sure
                            except KeyError:
                                continue
            else:
                print("JSON veri dosyası bulunamadı!")
        except Exception as e:
            print(f"Veri okuma hatası: {e}")

        return calisma_saniye, eglence_saniye

    def plan_olustur(self):
        """Ollama kullanarak kişiselleştirilmiş plan oluşturur"""
        try:
            calisma_saniye, eglence_saniye = self.verileri_oku()

            # Saniyeyi saat-dakika-saniye formatına çevir
            cal_saat = int(calisma_saniye // 3600)
            cal_dakika = int((calisma_saniye % 3600) // 60)
            cal_saniye = int(calisma_saniye % 60)

            eg_saat = int(eglence_saniye // 3600)
            eg_dakika = int((eglence_saniye % 3600) // 60)
            eg_saniye = int(eglence_saniye % 60)

            # Hesaplanan süreleri ekrana yazdır
            print(f"\n📊 Hesaplanan Süreler:")
            print(f"Toplam Çalışma Süresi: {cal_saat} saat {cal_dakika} dakika {cal_saniye} saniye")
            print(f"Toplam Süre: {eg_saat} saat {eg_dakika} dakika {eg_saniye} saniye")
            print(
                f"Toplam Süre (Çalışma + Eğlence): {cal_saat + eg_saat} saat {cal_dakika + eg_dakika} dakika {cal_saniye + eg_saniye} saniye")

            user_prompt = f"""
            Kullanıcının son çalışma verileri:
            - Toplam odaklı çalışma: {cal_saat} saat {cal_dakika} dakika {cal_saniye} saniye
            - Toplam dikkat dağılma süresi: {eg_saat} saat {eg_dakika} dakika {eg_saniye} saniye

            İstenenler:
            1. 3 maddede verimlilik analizi
            2. Günlere göre haftalık çalışma planı (Pzt-Cuma)
            3. 5 pratik odak artırma tekniği
            4. Çıktıyı markdown formatında hazırla
            """

            print("\n🤖 Ollama'ya sorgu gönderiliyor...")
            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={"temperature": 0.7}
            )
            plan = response['message']['content']
            print("\n✅ Plan başarıyla oluşturuldu!")
            return plan
        except Exception as e:
            error_msg = f"⚠️ Ollama hatası: {e}\nLütfen Ollama servisinin çalıştığından emin olun."
            print(error_msg)
            return error_msg


# Eğlence süresi hesaplama fonksiyonu
def calculate_entertainment_time():
    """JSON verilerini okur ve çalışma/eğlence sürelerini hesaplar"""
    base = Path("C:/Users/user/Desktop/projetoplu")
    head_json = base / "web_tracking" / "sonuc.json"
    activities_json = base / "activities.json"

    # Kamera (head) verisini oku
    try:
        if head_json.exists():
            raw_head = json.loads(head_json.read_text(encoding="utf-8"))
            if isinstance(raw_head, list):
                head_duration = sum(float(item.get("head_duration", 0)) for item in raw_head)
            elif isinstance(raw_head, dict):
                head_duration = float(raw_head.get("head_duration", 0))
            else:
                head_duration = 0
        else:
            head_duration = 0
    except:
        head_duration = 0

    # Web aktivitelerini oku
    try:
        if activities_json.exists():
            raw_act = json.loads(activities_json.read_text(encoding="utf-8"))
            if isinstance(raw_act, dict) and "activities" in raw_act:
                activities = raw_act["activities"]
            elif isinstance(raw_act, list):
                activities = raw_act
            else:
                activities = []
        else:
            activities = []
    except:
        activities = []

    eglence_saniye = head_duration  # Kamera verisi eğlence süresine dahil

    for act in activities:
        label = act.get("label", "")
        for entry in act.get("time_entries", []):
            try:
                bas = datetime.strptime(entry["start_time"], "%Y-%m-%d %H:%M:%S")
                bts = datetime.strptime(entry["end_time"], "%Y-%m-%d %H:%M:%S")
                sure = (bts - bas).total_seconds()
                if label != "Çalışma":  # Çalışma olmayan her şey eğlence
                    eglence_saniye += sure
            except:
                continue

    return eglence_saniye


# Giriş Ekranı
class LoginScreen(QWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.setWindowTitle("FocusTrack Giriş")
        self.setFixedSize(300, 200)
        layout = QVBoxLayout()

        self.label = QLabel("Kullanıcı Adı:")
        self.username_input = QLineEdit()
        self.login_button = QPushButton("Giriş Yap")
        self.login_button.clicked.connect(self.login)

        layout.addWidget(self.label)
        layout.addWidget(self.username_input)
        layout.addWidget(self.login_button)
        self.setLayout(layout)

    def login(self):
        username = self.username_input.text()
        if username.strip():
            self.stacked_widget.setCurrentIndex(1)
        else:
            QMessageBox.warning(self, "Hata", "Lütfen kullanıcı adı giriniz.")


# Ayarlar Penceresi
class SettingsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Ayarlar")
        self.setFixedSize(300, 150)
        layout = QVBoxLayout()

        self.work_label = QLabel("Çalışma Süresi (dk):")
        self.work_spin = QSpinBox()
        self.work_spin.setRange(10, 180)
        self.work_spin.setValue(parent.work_duration)

        self.break_label = QLabel("Mola Süresi (dk):")
        self.break_spin = QSpinBox()
        self.break_spin.setRange(1, 60)
        self.break_spin.setValue(parent.break_duration)

        save_button = QPushButton("Kaydet")
        save_button.clicked.connect(self.save_settings)

        layout.addWidget(self.work_label)
        layout.addWidget(self.work_spin)
        layout.addWidget(self.break_label)
        layout.addWidget(self.break_spin)
        layout.addWidget(save_button)

        self.setLayout(layout)

    def save_settings(self):
        self.parent().work_duration = self.work_spin.value()
        self.parent().break_duration = self.break_spin.value()
        self.accept()


# Plan Gösterme Diyaloğu
class PlanDialog(QDialog):
    def __init__(self, plan_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ollama Verimlilik Planı")
        self.setMinimumSize(800, 600)  # Daha büyük pencere

        layout = QVBoxLayout()

        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setText(plan_text)
        self.text_edit.setStyleSheet("""
            font-size: 14px;
            background-color: #1a1a1a;
            color: #e0e0e0;
            border: 1px solid #444;
            padding: 10px;
            border-radius: 8px;
        """)

        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.close)
        close_btn.setStyleSheet("""
            padding: 10px;
            font-size: 16px;
            background-color: #2a2a2a;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        layout.addWidget(self.text_edit)
        layout.addWidget(close_btn)

        self.setLayout(layout)


# Ana Panel
class FocusTrackApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FocusTrack Kontrol Paneli")
        self.setGeometry(500, 300, 400, 500)  # Daha büyük pencere
        self.work_duration = 25
        self.break_duration = 5

        self.processes = []
        self.tracking_processes = []
        self.shared_time = None
        self.timer = QTimer()
        self.remaining_seconds = self.work_duration * 60
        self.is_break = False
        self.total_duration = 0

        self.init_ui()
        self.init_tray()
        self.create_db()

    def init_ui(self):
        layout = QVBoxLayout()

        # Başlık
        title_label = QLabel("FocusTrack - Verimlilik Takip Sistemi")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            padding: 10px;
            color: #4fc3f7;
        """)
        layout.addWidget(title_label)

        self.status_label = QLabel("Durum: Hazır")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("font-size: 16px; padding: 5px;")

        self.timer_label = QLabel("25:00")
        self.timer_label.setAlignment(Qt.AlignCenter)
        self.timer_label.setStyleSheet("""
            font-size: 36px;
            font-weight: bold;
            padding: 15px;
            background-color: #1e1e1e;
            border-radius: 10px;
            border: 2px solid #333;
        """)

        # Butonlar
        self.start_btn = QPushButton("🚀 Takibi Başlat")
        self.start_btn.clicked.connect(self.start_tracking)
        self.start_btn.setStyleSheet("""
            padding: 12px;
            font-size: 16px;
            background-color: #2e7d32;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        self.stop_btn = QPushButton("⛔ Takibi Durdur")
        self.stop_btn.clicked.connect(self.stop_tracking)
        self.stop_btn.setStyleSheet("""
            padding: 12px;
            font-size: 16px;
            background-color: #c62828;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        self.ai_btn = QPushButton("🤖 Yapay Zeka Asistanı")
        self.ai_btn.clicked.connect(self.run_ollama_coach)
        self.ai_btn.setStyleSheet("""
            padding: 12px;
            font-size: 16px;
            background-color: #1565c0;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        self.graph_btn = QPushButton("📊 Grafikleri Göster")
        self.graph_btn.clicked.connect(self.show_graphs)
        self.graph_btn.setStyleSheet("""
            padding: 12px;
            font-size: 16px;
            background-color: #6a1b9a;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        self.settings_btn = QPushButton("⚙️ Ayarlar")
        self.settings_btn.clicked.connect(self.open_settings)
        self.settings_btn.setStyleSheet("""
            padding: 12px;
            font-size: 16px;
            background-color: #ff8f00;
            border-radius: 8px;
            border: 1px solid #555;
        """)

        # Süre bilgisi
        self.total_duration_label = QLabel("Toplam Süre: 00:00")
        self.total_duration_label.setAlignment(Qt.AlignCenter)
        self.total_duration_label.setStyleSheet("font-size: 16px; padding: 5px;")

        layout.addWidget(self.status_label)
        layout.addWidget(self.timer_label)
        layout.addWidget(self.start_btn)
        layout.addWidget(self.stop_btn)
        layout.addWidget(self.ai_btn)
        layout.addWidget(self.graph_btn)
        layout.addWidget(self.settings_btn)
        layout.addWidget(self.total_duration_label)

        self.setLayout(layout)
        self.timer.timeout.connect(self.update_timer)

    def update_timer(self):
        self.remaining_seconds -= 1
        self.total_duration += 1
        self.update_timer_label()

        if self.remaining_seconds <= 0:
            self.timer.stop()
            self.save_focus_session(self.work_duration if not self.is_break else 0)
            if not self.is_break:
                QMessageBox.information(self, "Süre Bitti", "Çalışma süresi sona erdi. Molaya çıkabilirsin!")
                self.remaining_seconds = self.break_duration * 60
                self.is_break = True
                self.timer.start(1000)
            else:
                QMessageBox.information(self, "Mola Bitti", "Moladan dönebilirsin!")
                self.remaining_seconds = self.work_duration * 60
                self.is_break = False
                self.timer.start(1000)

        self.update_total_duration_label()

    def update_total_duration_label(self):
        minutes = self.total_duration // 60
        seconds = self.total_duration % 60
        self.total_duration_label.setText(f"Toplam Süre: {minutes:02}:{seconds:02}")

    def init_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(
            QIcon("icon.png") if os.path.exists("icon.png") else self.style().standardIcon(QStyle.SP_ComputerIcon))
        self.tray.setVisible(True)

        tray_menu = QMenu()
        restore_action = QAction("Geri Yükle", self)
        restore_action.triggered.connect(self.showNormal)
        tray_menu.addAction(restore_action)

        quit_action = QAction("Çıkış", self)
        quit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(quit_action)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(lambda reason: self.on_tray_activated(reason))

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.showNormal()

    def create_db(self):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS focus_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                duration INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def open_settings(self):
        dialog = SettingsDialog(self)
        dialog.exec()

    def start_tracking(self):
        try:
            self.status_label.setText("Durum: Takip Başladı")
            self.status_label.setStyleSheet("font-size: 16px; padding: 5px; color: #4caf50;")
            self.remaining_seconds = self.work_duration * 60
            self.is_break = False
            self.update_timer_label()
            self.timer.start(1000)

            # Paylaşılan zaman değişkenini oluştur
            self.shared_time = multiprocessing.Value('d', 0.0)

            # Kamera takip süreçlerini başlat
            head_pose_process = multiprocessing.Process(
                target=head_pose_project,
                args=(self.shared_time,)
            )
            dikkat_process = multiprocessing.Process(
                target=dikkat_takip,
                args=(self.shared_time,)
            )

            head_pose_process.start()
            dikkat_process.start()

            self.tracking_processes = [head_pose_process, dikkat_process]

            # Web takip sürecini başlat
            run_both_path = r"C:\Users\user\Desktop\projetoplu\web_tracking\run_both.py"
            web_process = subprocess.Popen(
                [sys.executable, run_both_path],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            self.processes.append(web_process)

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Takip başlatılamadı:\n{e}")

    def stop_tracking(self):
        try:
            self.timer.stop()

            # Kamera takip süreçlerini durdur
            for process in self.tracking_processes:
                if process.is_alive():
                    process.terminate()
            self.tracking_processes = []

            # Web takip süreçlerini durdur
            for proc in self.processes:
                proc.terminate()
            self.processes = []

            # Eğlence süresini hesapla
            entertainment_seconds = calculate_entertainment_time()
            self.show_entertainment_time(entertainment_seconds)

            self.status_label.setText("Durum: Takip Durduruldu")
            self.status_label.setStyleSheet("font-size: 16px; padding: 5px; color: #f44336;")
            self.timer_label.setText("00:00")

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Takip durdurulamadı:\n{e}")

    def show_entertainment_time(self, total_seconds):
        minutes = int(total_seconds) // 60
        seconds = int(total_seconds) % 60

        msg = QMessageBox()
        msg.setWindowTitle("Süre Bilgisi")
        msg.setText(f"""<b>Toplam Süre:</b><br>
                     {minutes} dakika {seconds} saniye<br><br>
                     <i>Program arkaplanda durduruldu</i>""")
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec()

    def update_timer_label(self):
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.timer_label.setText(f"{minutes:02}:{seconds:02}")

    def save_focus_session(self, minutes):
        if minutes > 0:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("INSERT INTO focus_sessions (timestamp, duration) VALUES (?, ?)",
                      (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), minutes))
            conn.commit()
            conn.close()

    def run_ollama_coach(self):
        try:
            # Kullanıcıya bilgi ver
            info_box = QMessageBox(self)
            info_box.setWindowTitle("Bilgi")
            info_box.setText("Veriler analiz ediliyor ve kişiselleştirilmiş plan oluşturuluyor...\n"
                             "Bu işlem birkaç saniye sürebilir.")
            info_box.setStandardButtons(QMessageBox.NoButton)
            info_box.show()

            # GUI'nin güncellenmesini sağla
            QApplication.processEvents()

            # Ollama koçunu başlat
            koc = OllamaVerimlilikKocu()
            plan = koc.plan_olustur()

            # Bilgi kutusunu kapat
            info_box.done(0)

            # Planı diyalogda göster
            dialog = PlanDialog(plan, self)
            dialog.exec_()

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Ollama koçu çalıştırılamadı:\n{e}")

    def show_graphs(self):
        try:
            # JSON dosya yolu
            dosya_yolu = r"C:\Users\user\Desktop\projetoplu\sonuc.json"

            # JSON dosyasını yükle
            with open(dosya_yolu, 'r', encoding='utf-8') as f:
                veriler = json.load(f)

            # Verileri temizle ve zaman hesaplamaları yap
            aktiviteler = []
            for item in veriler:
                if "name" in item and "label" in item and "time_entries" in item:
                    for entry in item["time_entries"]:
                        try:
                            baslangic = datetime.strptime(entry["start_time"], "%Y-%m-%d %H:%M:%S")
                            bitis = datetime.strptime(entry["end_time"], "%Y-%m-%d %H:%M:%S")
                            sure_saniye = (bitis - baslangic).total_seconds()
                            aktiviteler.append({
                                "Aktivite": item["name"],
                                "Kategori": item["label"],
                                "Başlangıç": baslangic,
                                "Bitiş": bitis,
                                "Süre (sn)": sure_saniye
                            })
                        except KeyError:
                            continue

            if not aktiviteler:
                QMessageBox.warning(self, "Uyarı", "JSON dosyasında geçerli zaman girişi bulunamadı")
                return

            df = pd.DataFrame(aktiviteler)

            # 1. Pasta Grafiği: Kategori Dağılımı
            plt.figure(figsize=(10, 6))
            kategori_dagilimi = df.groupby("Kategori")["Süre (sn)"].sum()
            plt.pie(kategori_dagilimi,
                    labels=kategori_dagilimi.index,
                    autopct='%1.1f%%',
                    startangle=90,
                    colors=['#FF9999', '#66B3FF'])
            plt.title('Zaman Dağılımı (Kategorilere Göre)')
            plt.axis('equal')
            plt.tight_layout()
            plt.savefig('kategori_dagilimi.png')
            plt.show()

            # 2. Çubuk Grafik: En Uzun Aktiviteler
            plt.figure(figsize=(12, 8))
            aktivite_sureleri = df.groupby("Aktivite")["Süre (sn)"].sum().sort_values(ascending=False).head(10)
            aktivite_sureleri.plot(kind='bar', color='skyblue')
            plt.title('En Uzun Süreli Aktiviteler (Toplam Süre)')
            plt.xlabel('Aktivite Adı')
            plt.ylabel('Toplam Süre (Saniye)')
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            plt.savefig('aktivite_sureleri.png')
            plt.show()

            # 3. Zaman Çizelgesi Grafiği
            plt.figure(figsize=(14, 8))

            # Aktivite isimlerini numaralandır
            aktiviteler_liste = df['Aktivite'].unique()
            aktivite_to_num = {akt: i for i, akt in enumerate(aktiviteler_liste)}

            renkler = plt.cm.tab20(np.linspace(0, 1, len(aktivite_to_num)))

            for idx, row in df.iterrows():
                plt.plot([row['Başlangıç'], row['Bitiş']],
                         [aktivite_to_num[row['Aktivite']]] * 2,
                         color=renkler[aktivite_to_num[row['Aktivite']]],
                         linewidth=10)

            plt.yticks(range(len(aktivite_to_num)), list(aktivite_to_num.keys()))
            plt.title('Aktivite Zaman Çizelgesi')
            plt.xlabel('Zaman')
            plt.ylabel('Aktivite')
            plt.grid(True, axis='x', linestyle='--', alpha=0.7)
            plt.tight_layout()
            plt.savefig('zaman_cizelgesi.png')
            plt.show()

            # 4. Kümelenmiş Çubuk Grafik (Kategori ve Aktivite)
            plt.figure(figsize=(14, 8))
            kume_df = df.groupby(['Kategori', 'Aktivite'])["Süre (sn)"].sum().unstack()
            kume_df.plot(kind='bar', stacked=True, colormap='viridis')
            plt.title('Kategori ve Aktivitelere Göre Zaman Dağılımı')
            plt.ylabel('Toplam Süre (Saniye)')
            plt.xlabel('Kategori')
            plt.xticks(rotation=0)
            plt.legend(title='Aktivite', bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.tight_layout()
            plt.savefig('kume_cubuk.png')
            plt.show()

            QMessageBox.information(self, "Başarılı", "4 grafik başarıyla oluşturuldu ve gösterildi!")

        except FileNotFoundError:
            QMessageBox.critical(self, "Hata", f"{dosya_yolu} dosyası bulunamadı!")
        except json.JSONDecodeError:
            QMessageBox.critical(self, "Hata", "Geçersiz JSON formatı!")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Grafik oluşturma hatası: {str(e)}")


# Stil ayarı (karanlık tema)
def apply_dark_theme(app):
    app.setStyleSheet("""
        QWidget {
            background-color: #121212;
            color: #e0e0e0;
            font-family: 'Segoe UI';
            font-size: 14px;
        }
        QLabel {
            color: #e0e0e0;
        }
        QPushButton {
            background-color: #1f1f1f;
            border: 1px solid #333;
            padding: 8px;
            border-radius: 8px;
            min-height: 30px;
        }
        QPushButton:hover {
            background-color: #292929;
        }
        QPushButton:pressed {
            background-color: #373737;
        }
        QLineEdit, QSpinBox {
            background-color: #1a1a1a;
            border: 1px solid #444;
            padding: 6px;
            border-radius: 6px;
        }
        QDialog {
            background-color: #121212;
        }
        QMenu {
            background-color: #222;
            color: #eee;
            border: 1px solid #444;
        }
        QMenu::item:selected {
            background-color: #333;
        }
        QTextEdit {
            background-color: #1a1a1a;
            color: #e0e0e0;
            border: 1px solid #444;
            padding: 10px;
            border-radius: 8px;
        }
        QMessageBox {
            background-color: #1e1e1e;
        }
        QMessageBox QLabel {
            color: #e0e0e0;
        }
        QMessageBox QPushButton {
            background-color: #2a2a2a;
            padding: 6px 12px;
            border-radius: 6px;
        }
    """)


# Uygulama Başlat
def main():
    app = QApplication(sys.argv)
    apply_dark_theme(app)

    stacked_widget = QStackedWidget()
    stacked_widget.setFixedSize(400, 500)  # Daha büyük pencere

    login_screen = LoginScreen(stacked_widget)
    main_panel = FocusTrackApp()

    stacked_widget.addWidget(login_screen)
    stacked_widget.addWidget(main_panel)

    stacked_widget.setCurrentIndex(0)
    stacked_widget.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
