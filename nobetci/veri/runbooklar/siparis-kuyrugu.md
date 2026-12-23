# Runbook: Sipariş kuyruğunun birikmesi

## Belirti
Siparişler oluşur ama onay e-postası gecikir. Kuyruktaki mesaj sayısı sürekli artar.

## Ne yapılır
1. Tüketici (consumer) servisinin ayakta olduğunu kontrol et.
2. Servis ayaktaysa kopya sayısını ikiden dörde çıkar.
3. Hatalı mesajları dead-letter kuyruğundan incele.
