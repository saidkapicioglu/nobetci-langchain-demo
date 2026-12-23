# Runbook: Rollback nasıl yapılır

## Kural
Canlıda rollback için nöbetçi developer'ın onayı şarttır. Mesai dışında ikinci bir onay gerekmez.

## Adımlar
1. Deploy ekranında servisi seç, bir önceki sürümü işaretle.
2. Rollback'i başlat, yaklaşık 2 dakika sürer.
3. Sağlık kontrolü yeşile dönünce son 5 dakikanın hata oranına bak.
4. Olay kanalına sürüm ve saat bilgisini yaz.
