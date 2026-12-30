# SHEPHERD D3800 v1

Sekiz veri setinden seçilen 3.800 örnek için tek cihazda çalışan değerlendirme aracı.
[Görevler ve yöntem](protocol.md) · [Kaynak sürümleri](manifest.json)

Bu depoda ham sorular, cevap dosyaları ve model sonuçları bulunmaz. Program sabit soru
indeksinden paneli yerelde oluşturur. Sonuçlar yalnızca sizin bilgisayarınıza yazılır.

## Kurulum

    git clone https://github.com/theOguz16/shepherd-d3800.git
    cd shepherd-d3800

Python 3.12, pip, venv, internet erişimi ve çalışan bir Docker Linux motoru önerilir.
Windows’ta python3 yerine py -3.12 kullanabilirsiniz.

## Tek komut

MODEL_YOLU yerine kendi klasörünüzü veya Hugging Face üzerindeki kurum/model adını yazın.

    python3 run.py --model "MODEL_YOLU" --quantization all

İlk açılışta yerel .venv oluşturulur, bağımlılıklar ve sabit veri sürümleri indirilir.
BF16, INT8, INT4 sırayla çalışır. Tek biçim için all yerine bf16, int8, int4 veya fp32 seçin.
Varsayılan bf16. CUDA varsa kullanılır, aksi halde CPU seçilir. Apple Silicon için
--device mps denenebilir. Cihazda modelin tamamı ve ara hesaplar için yer olmalıdır.
Model gizliyse Hugging Face erişimini önceden yapılandırın. Belirli bir sürüm için
--revision ile commit kimliğini girin.

**Geri gönderilecek dosya** terminalde “Send this archive” satırındaki
results/D3800-FULL-*-all.zip dosyasıdır. Tek biçim için “Result” satırını kullanın.
İletmeden önce içeriği gözden geçirin. Araç sonuçları otomatik göndermez.

- report.pdf ve scores.csv görev puanlarını gösterir. CSV 0–1 ölçeğindedir.
- predictions.jsonl soru kimliğini, seçenek puanlarını veya model metnini ve puanı içerir.
- run.json model adını, dosya özetlerini veya sürümünü, cihazı, yazılım sürümlerini ve dönüştürülen ağırlıkları içerir. Ağırlıklar pakete girmez.

## Kısa deneme ve devam

    python3 run.py --model "MODEL_YOLU" --quantization all --smoke --defer-code

Sekiz görevden birer soru, üretim başına en çok dört token kullanılır. SMOKE bilimsel sonuç değildir.
Docker yoksa tam komuta sadece --defer-code ekleyin. 3.800 yanıt kaydedilir.
MBPP ve HumanEval puanları boş kalır. Docker açıldıktan sonra aynı bilgisayarda
aynı komutu --defer-code olmadan çalıştırın. Kayıtlı yanıtlar test edilir.
PENDING-CODE dosyasını nihai sonuç olarak göndermeyin.

Kesinti sonrası aynı komutu aynı klasörde tekrarlayın. Her soru sonunda kayıt alınır.
Aynı çıktı dizinine eşzamanlı iki işlem başlatmayın. Baştan başlamak için --output yeni_dizin kullanın.
Önbellek varsayılan olarak ~/.cache/shepherd-d3800 altındadır. D3800_CACHE ile değiştirilebilir.
Ortam kurulduktan sonra çevrimdışı puanlama kontrolleri için .venv/bin/python check.py çalıştırılabilir.

## Kapsam

Transformers AutoModelForCausalLM ile özel uzaktan kod olmadan açılabilen,
tokenizer dosyaları bulunan, nicemlenmemiş safetensors metin modelleri desteklenir.
GGUF, yalnızca API üzerinden erişilen ve önceden nicemlenmiş modeller bu sürümün kapsamı dışındadır.
Bağlam tüm giriş ve üretim bütçesini karşılamalıdır. Sessiz kırpma yapılmaz.
Ham metin, sıfır örnek, greedy üretim kullanılır. Başlangıç için tokenizer veya model BOS,
yoksa EOS kullanılır. Token sınırı uyuşmazlığında işlem durur.

INT8 ve INT4 kalite simülasyonudur. Giriş ve çıkış embedding katmanları hariç
2 ve 3 boyutlu kayan noktalı ağırlıkların son ekseninde 64’lü gruplar kullanılır.
Simetrik yuvarlama, BF16 ölçek, BF16 hesaplama uygulanır. Paketli tamsayı çekirdeği,
bellek veya hız ölçümü yapılmaz. Katman kapsamı mimariye göre değişebilir.
Önceki modele özel deneylerle eşdeğerlik için önce aynı referans modeli karşılaştırın.

Kod yanıtları yalnızca ağsız, kaynakları sınırlı, geçici Docker konteynerlerinde test edilir.
Güvenilmeyen kodlar için ayrılmış bir test makinesi kullanın. Docker erişimi gereklidir.
Bu sürüm tek cihazda çalışır. protocol.md içindeki laboratuvara özgü iki cihazlı çapraz kontrolü yapmaz.
Resmî veri setlerinin tam puanları olarak raporlamayın.

## Veri kaynakları

Ham veri dağıtılmaz. manifest.json sabit kaynak adreslerini ve SHA-256 değerlerini,
index.jsonl seçimleri içerir. Her çalıştırmada 3.800 model girdisinin tamamı doğrulanır.
Kaynak kartları ve kullanım koşulları için Hugging Face üzerinde nyu-mll/blimp,
allenai/ai2_arc, google/boolq, cais/mmlu, facebook/belebele (zho_Hans),
openai/gsm8k, google-research-datasets/mbpp ve openai/openai_humaneval depolarına bakın.

## Doğrulama durumu

[GitHub Actions doğrulaması](https://github.com/theOguz16/shepherd-d3800/actions/runs/52750638238) temiz Ubuntu ortamında geçti. Sentetik modelle BF16 modunda 3.800 girdi, sekiz görev, 300 izole kod testi ve teslim arşivleri kontrol edildi. BF16, INT8 ve INT4 için ayrıca görev başına birer örnek çalıştırıldı.

Test modeli üretimi hemen sonlandırır. Bu koşu gerçek model başarısını, uzun yanıt üretimini veya INT8 ve INT4 ile tam paneli doğrulamaz. Sonuç dosyaları yayımlanmaz.

Yazma yetkisi olanlar Actions → D3800 end-to-end → Run workflow ile testi tekrarlayabilir.
