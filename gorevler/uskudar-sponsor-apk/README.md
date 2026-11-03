# Üsküdar Sponsor Turu — Android APK

Üreten: Claude Opus (bulut oturumu), 2026-11-03.
Kaynak: claude.ai yapıtı "Üsküdar Sponsor Turu" (vize haftası yemek sponsorluğu, 23 mekan, 2 günlük rota).

## Telefona kurmak

1. Telefonda bu dosyayı aç: `uskudar-sponsor-turu.apk` (GitHub'da dosyaya gir → "Download raw file").
2. İndirilenlerden APK'ya dokun. Android "bilinmeyen kaynaklardan yükleme" izni isterse
   tarayıcıya (Chrome) bu izni ver.
3. Play Protect uyarı verebilir (imza Play Store'dan değil): "Yine de yükle".
4. Ana ekranda **Üsküdar Turu** simgesi çıkar.

## Ne yapar

- Yapıtın HTML'i `app/assets/index.html` olarak gömülü; internetsiz de açılır
  (yalnızca yazı tipleri internet varsa Google Fonts'tan gelir, yoksa sistem fontu).
- **Ara** → telefonun çeviricisini numara yazılı açar.
- **Harita** → Google Maps uygulamasında mekanı açar.
- **Kopyala / Özeti kopyala** → Android panosuna yazar (`Bridge.java`).
- Durumlar ve notlar uygulamanın kendi depolamasında kalır, uygulama kapanınca silinmez.
  Uygulamayı kaldırırsan silinir.

## Yeniden derlemek

`./build.sh` — Gradle yok; doğrudan Android build-tools 34 (aapt2, d8, zipalign, apksigner) ve JDK.
`debug.keystore` imza anahtarı; güncelleme yaparken aynı anahtarla imzalanmalı,
yoksa telefon "uygulama yüklenmedi" der (önce eskisini kaldırmak gerekir).
