# Operatör simülasyonu (2027-2028)

Üreten: Claude (bulut oturumu), 28 Aralık 2026. Bağlantılı: [[../2027-simulasyon/README|2027 simülasyonu]]

100.000.000 yol. Her yol tek bir mobil abonenin 24 ayı (4 çekirdekte ~51 sn). Sonuçlar: `sonuc_100milyon.json`.

```
gcc -O3 -march=native -ffast-math -fopenmp operator.c -o operator -lm
./operator 100000000 2027 > sonuc.json
./operator 2000000 5 sadakat=0.12 kota_pay=1.5     # varsayım değiştirme
```

Varsayımlar `operator.c` başındaki `PARAMS` bloğunda. `[V]` veriden, `[Y]` kişisel yargı.

## Tanımlar

- **Fahiş zam:** tek bir zammın, aynı süredeki enflasyonun üstüne %15'ten fazla fiyat bindirmesi.
- **Çekmeme:** abonenin düzenli bulunduğu yerde kapsama sorunu olan en az bir ay.
- **Ek masraf:** ek paket + beklenmedik ücret + cayma bedeli.
- **Bant daraltma** devlet kararıdır, operatör sorunu sayılmaz ve "sorunsuz" hesabına girmez.

## Sınırlar

- Operatörler birbirinden ayrılmadı: güvenilir, operatör bazında karşılaştırılabilir veri bulunamadı.
- Çekmeme, yerel kesinti, sadakat zammı ve kota payı oranları yargıdır. Ölçülmüş istatistik gibi kullanılmamalı.
- Fatura dağılımı ARPU'dan (397-437 TL) ve ~%30 vergiden türetildi, cihaz taksiti dahil değil.
