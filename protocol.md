# 32D • Ortak panel v1

Bu panel, önceden seçilmiş modellerin görev performansını karşılaştırır. Aynı soru kimlikleri ve aynı kullanıcıya görünen metin tüm modellerde korunur. Puanla seçilen modelin bağımsız teyidi yeni bir panel gerektirir. Bu panel optimizasyon, kalibrasyon, few-shot örneği ve quantization kalibrasyonu için kullanılmaz. Ön eğitimde veya diğer mimarilerin önceki araştırmalarında görülmediği varsayılmaz.

32B dışlama listesi ve 32C.1 Han karakteri taraması kullanılır. Örnekleme sırası 32004 tohumu, sabit kaynak sürümü, sıra numarası ve satır içeriğinden SHA-256 ile oluşturulur. NFKC ve sözcük normalizasyonundan sonra yinelenen ana metinler alınmaz. BLiMP için iki cümle de kontrol edilir. Nihai seçimde cevap etiketine, modelin başarısına veya MiniMind2 token sayısına bakılmaz.

|Görev|Adet|Seçim|Birincil ölçüm|
|---|---:|---|---|
|BLiMP|750|Önceki dört alt görev hariç 63 aileye yaklaşık eşit|İyi cümlenin toplam log olasılığı daha yüksek|
|ARC-Challenge|500|Dört seçenekli test|Seçenek toplam log olasılığı|
|BoolQ|500|Google validation, pasaj başına bir soru|no / yes|
|MMLU|750|all/test içindeki 57 konudan yaklaşık eşit|A–D|
|Belebele zho_Hans|800|Her pasajdan bir soru ve 312 pasajdan ikinci soru|A–D|
|GSM8K|200|main/test|Son #### sonrası sayısal eşleşme|
|MBPP|150|full/test|Tek greedy üretimde üç standart test|
|HumanEval|150|test|Tek greedy üretimde birim testleri|

Sıfır örnek, düz metin, sohbet şablonu yok. Seçenek puanlamasında yalnız devam puanlanır. Eşitlikler ayrıca kaydedilir, eşit en iyi seçenekler kesirli puan alır. GSM8K için İngilizce son cevap yönergesi eklenir. GSM8K ve MBPP en çok 512, HumanEval 1024 yeni token kullanır. Kod çalıştırma yalnız 32C.2 izolasyonunda yapılır. Bağlam yetmezse sessiz kesme, örnek değiştirme veya tek modelden satır düşürme yapılmaz. Önce uyumluluk sorunu raporlanır.

Her görev ayrı raporlanır. Toplu sonuç verilirse görevlerin eşit ağırlıklı ortalaması ve mikro ortalama ayrılır. Bunlar alt küme puanlarıdır. Aynı kaynak modelin native sürümüyle farklar soru bazında eşleştirilir. Ortak pasajlar birlikte yeniden örneklenir. MMLU konu ve BLiMP aile dağılımı korunur. Ham NLL farklı tokenizerlar arasında kıyaslanmaz. Donanım karşılaştırmasında aynı girdiler ve kontrollü üretim uzunluğu kullanılır, cihazlar arası sonuçlar tek gecikme değeri olarak birleştirilmez.

MSI için beş seçenek görevi, Mac için üç üretim görevi planlanır. Ayrı 32005 sıralaması ile her görevden %10 tam soru çapraz kontrol için önceden işaretlenir. Bu satırlar ek bağımsız örnek sayılmaz. Bir cihaz değişikliği olması halinde cihaz, model ve soru bazında kayıt tutulur. Karar veya üretilen metin uyuşmazlığında ilgili görev için ortak Mac referansına dönülür. Bu liste gerçek donanım doğrulamasının yerini tutmaz.
