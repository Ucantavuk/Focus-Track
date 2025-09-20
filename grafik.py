import json
import matplotlib.pyplot as plt
from datetime import datetime
import pandas as pd
import numpy as np
import os

# JSON dosyasını yükle
dosya_yolu = r"C:\Users\user\Desktop\projetoplu\sonuc.json"

try:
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
        raise ValueError("JSON dosyasında geçerli zaman girişi bulunamadı")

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
    kume_df = df.groupby(['Kategori', 'Aktivite'])['Süre (sn)'].sum().unstack()
    kume_df.plot(kind='bar', stacked=True, colormap='viridis')
    plt.title('Kategori ve Aktivitelere Göre Zaman Dağılımı')
    plt.ylabel('Toplam Süre (Saniye)')
    plt.xlabel('Kategori')
    plt.xticks(rotation=0)
    plt.legend(title='Aktivite', bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig('kume_cubuk.png')
    plt.show()

    print("Grafikler başarıyla oluşturuldu ve kaydedildi!")

except FileNotFoundError:
    print(f"Hata: {dosya_yolu} dosyası bulunamadı!")
except json.JSONDecodeError:
    print("Hata: Geçersiz JSON formatı!")
except Exception as e:
    print(f"Beklenmeyen hata: {str(e)}")