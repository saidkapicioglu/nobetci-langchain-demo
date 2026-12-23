# Runbook: Veritabanı bağlantı havuzu dolması

## Belirti
Logda "bağlantı havuzu dolu" ve TimeoutError görülür. Servis 500 döner, bekleyen istek sayısı artar.

## Ne yapılır
1. Son deploy veritabanı ayarlarına dokunduysa önce bir önceki sürüme rollback yap.
2. Rollback sonrası logda havuzun max=50 olduğunu doğrula.
3. Havuz boyutunu canlıda elle büyütmek yasaktır, aynı veritabanını kullanan diğer servisler bağlantısız kalır.

## Kime haber verilir
15 dakikada düzelmezse veritabanı ekibinin nöbetçisini ara.
