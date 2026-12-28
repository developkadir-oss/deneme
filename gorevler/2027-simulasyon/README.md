# 2027 simülasyonu

Üreten: Claude (bulut oturumu), 28 Aralık 2026.

1.000.000 yol × 12 ay. Çalıştırma: `python3 sim2027.py [yol] [seed]` (numpy yeterli, 1 milyon yol ~11 sn).
Sonuçlar `sonuc_1000000_2027.json` içinde: her ay için p10, p50, p90 ve birikimli olay olasılıkları.

## Varsayımların kaynağı

| Varsayım | Dayanak |
|---|---|
| USD/TRY yolu | TCMB Aralık 2026 anketi, 12 ay sonrası 61,89 |
| Enflasyon merkezi %26,7 | Anket %24,11 + önceki iki yılın sapma ortalamasının yarısı. Aralık 2024 anketi 27,07 → gerçekleşen ~30,9; Aralık 2025 anketi 23,35 → ~30 |
| Enflasyon mevsimselliği | 2025 ve 2026 aylık TÜFE |
| Brent | EIA Aralık 2026 STEO, 2027 ortalaması ~85 $ |
| Fed | Aralık 2026 nokta grafiği, 2027 medyanı %4,6; resesyon yollarında indirim |
| Ukrayna ateşkesi | Tahmin piyasası: Mart %10, Haziran %17, Aralık %33 |
| Resesyon ~%21 | Goldman %20, J.P. Morgan %30 |
| Marmara M7+ | 30 yıllık %47-70 tahminlerinin yıllığa çevrilmesi |

**Kişisel yargı olanlar (veriden gelmiyor):** Hürmüz'ün açılma hızı, kur şoku olasılığı, erken seçim
olasılığı, varlıkların sürüklenmesi, oynaklıkları ve korelasyonları, TCMB tepki kuralı.

## Sınırlar

- 1 milyon yol sadece örnekleme gürültüsünü siler. Varsayım yanlışsa sonuç da yanlıştır.
- TCMB'nin enflasyona rağmen sert faiz indirdiği bir rejim değişikliği modelde yok.
- Politika faizi getirisi brüttür, stopaj düşülmemiştir.
- Yatırım tavsiyesi değildir.

## Ek: 1 milyar yol (28 Aralık 2026)

`python3 milyar.py 1000000000 200000 4 sonuc_1milyar.json` (4 çekirdekte 33 dakika). Model aynı, yollar saklanmıyor,
histogramda toplanıyor. Medyanlar 1 milyonluk koşudan en fazla %0,12 farklı. Kazanç nadir senaryolarda:
JSON'da %0,1 ve %99,9 uçları ile olay sayaçları var. Bu uçlar varsayımlara medyandan çok daha duyarlıdır.
