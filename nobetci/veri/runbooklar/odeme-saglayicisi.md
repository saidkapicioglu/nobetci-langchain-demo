# Runbook: Ödeme sağlayıcısı kesintisi

## Belirti
Müşterilerin kartından para çekilemez. Logda sağlayıcıdan gelen 502 veya 503 cevapları görülür, bizim veritabanımız sağlıklıdır.

## Ne yapılır
1. Sağlayıcının durum sayfasını kontrol et.
2. Yedek sağlayıcıya geçiş anahtarını (feature flag) aç.
3. Müşteri hizmetlerine bilgi ver.
