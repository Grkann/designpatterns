# Yemek Sipariş ve Teslimat Sistemi

Tasarım Kalıpları dersi dönem projesi. Bir yemek siparişi sepetten teslimata kadar sekiz GoF kalıbıyla yönetilir: **Builder** ve **Factory Method** (yaratımsal), **Adapter** ve **Decorator** (yapısal), **Strategy**, **State**, **Observer** ve **Command** (davranışsal). Proje tarayıcı arayüzüyle ya da konsoldan çalıştırılabilir.

## Hızlı başlangıç

Python 3.10 veya üstü yeterlidir. Yalnızca standart kütüphane kullanılır; uygulama ve arayüz için kurulum gerekmez. Komutlar proje klasöründe çalıştırılır.

```bash
git clone https://github.com/Grkann/designpatterns.git
cd designpatterns

python -m arayuz          # tarayıcı arayüzü: http://127.0.0.1:8000 kendiliğinden açılır (kapatmak: Ctrl+C)
python main.py            # konsol demo senaryosu (3 sipariş akışı)

pip install pytest        # yalnızca testler için
python -m pytest -q       # tüm testler
```

8000 portu doluysa başka bir port verilebilir: `python -m arayuz 8080`. Arayüzde sağ üstteki **Sıfırla** tüm siparişleri ve sepeti temizler; her adım serbestçe denenebilir. Bilerek kural dışı işlemler de yapılabilir: kolaya "duble et" eklemek, kurumsal siparişte kupon girmek, yoldaki siparişi iptal etmek gibi. Bu durumlarda ilgili kalıbın verdiği hata ekranda gösterilir.

## Proje yapısı

```
siparis/                  çekirdek: kalıpların uygulandığı kod
  builder.py              Builder  — OrderBuilder, Individual/CorporateOrderBuilder, OrderDirector
  menu.py                 Decorator — MenuItem, Dish, ItemExtra ve ekstralar
  cart.py                 Command  — Cart, CartCommand ve komutlar, CartHistory (geri al / yinele)
  notification_channels.py  Factory Method — CustomerNotifier, Sms/Email/Push/WhatsAppNotifier, bildirim kanalları
  delivery.py             Strategy — DeliveryStrategy, 5 teslimat yöntemi, PriceCalculator
  payment.py              Adapter  — PaymentGateway, KolayPay/GlobalCard adaptörleri, yedekli ödeme
  external/               Adaptee'ler — değiştiremediğimiz dış ödeme servislerini taklit eder
  order_state.py          State    — OrderState ve 7 durum sınıfı
  notifications.py        Observer — OrderSubject, OrderObserver, OrderEvent
  observers.py            Observer — restoran paneli, kurye, iade, denetim günlüğü, analitik
  order.py, checkout.py   Order (Context/Subject/Product) ve ödeme akışı
arayuz/                   tarayıcı arayüzü (http.server + tek sayfa HTML/JS); yeni kalıp eklemez
main.py                   konsol demo senaryosu
tests/                    birim ve entegrasyon testleri
```

## Kullanılan kalıplar ve rollerin karşılandığı tipler

| Kalıp | Grup | Dosya | Roller → Tipler |
|---|---|---|---|
| Builder | Yaratımsal | `siparis/builder.py` | Builder → `OrderBuilder` · ConcreteBuilder → `IndividualOrderBuilder`, `CorporateOrderBuilder` · Director → `OrderDirector` · Product → `Order` |
| Factory Method | Yaratımsal | `siparis/notification_channels.py` | Creator → `CustomerNotifier` · ConcreteCreator → `SmsNotifier`, `EmailNotifier`, `PushNotifier`, `WhatsAppNotifier` · Product → `NotificationChannel` · ConcreteProduct → `SmsChannel`, `EmailChannel`, `PushChannel`, `WhatsAppChannel` |
| Adapter | Yapısal | `siparis/payment.py` | Target → `PaymentGateway` · Adapter → `KolayPayAdapter`, `GlobalCardAdapter` · Adaptee → `KolayPayClient`, `GlobalCardSDK` · Client → `CheckoutService`, `RefundHandler` |
| Decorator | Yapısal | `siparis/menu.py` | Component → `MenuItem` · ConcreteComponent → `Dish` · Decorator → `ItemExtra` · ConcreteDecorator → `ExtraCheese`, `ExtraSauce`, `DoubleMeat`, `LargePortion`, `GlutenFreeBase`, `DrinkUpgrade`, `ExtraDip` |
| Strategy | Davranışsal | `siparis/delivery.py` | Strategy → `DeliveryStrategy` · ConcreteStrategy → `StandardDelivery`, `ExpressDelivery`, `PickupDelivery`, `ScheduledDelivery`, `BadWeatherExpressDelivery` · Context → `PriceCalculator` · Client → `CheckoutService` |
| State | Davranışsal | `siparis/order_state.py` | Context → `Order` · State → `OrderState` · ConcreteState → `AwaitingPaymentState`, `ReceivedState`, `PreparingState`, `OnTheWayState`, `ReadyForPickupState`, `DeliveredState`, `CancelledState` |
| Command | Davranışsal | `siparis/cart.py` | Command → `CartCommand` · ConcreteCommand → `AddItemCommand`, `AddMenuCommand`, `RemoveItemCommand`, `ClearCartCommand`, `ChangeQuantityCommand` · Receiver → `Cart` · Invoker → `CartHistory` · Client → `DemoApp` |
| Observer | Davranışsal | `siparis/notifications.py`, `siparis/observers.py` | Subject → `OrderSubject` · ConcreteSubject → `Order` · Observer → `OrderObserver` · ConcreteObserver → `SmsNotifier` / `EmailNotifier` / `PushNotifier`, `RestaurantPanel`, `CourierDispatcher`, `RefundHandler`, `AuditLogObserver`, `AnalyticsObserver` |

Tüm arayüzler `abc.ABC` + `@abstractmethod` ile açıkça tanımlanmıştır. Dile gömülü kalıp karşılığı (lambda vb.) ve kütüphane/çerçeve kalıbı kullanılmamıştır; Observer dahil hepsi elle yazılmıştır.

`FailoverPaymentGateway` (yedekli ödeme) da `PaymentGateway` arayüzünü uygular: birincil sağlayıcı reddederse ikincisine geçer. Bu sayede `CheckoutService` ve `RefundHandler` hiç değişmeden yedekli ödeme desteği kazanır.

## Kalıplar birbirine nasıl bağlanıyor?

```
Cart + CartHistory  (Command: ekle / çıkar / miktar değiştir / temizle, geri al / yinele)
        │ cart.items
        ▼
IndividualOrderBuilder / CorporateOrderBuilder  (+ OrderDirector hazır menüler)
        │ build()
        ▼
      Order  ◄── items: MenuItem (Dish + ItemExtra dekoratörleri)
        │
CheckoutService.checkout(order, DeliveryStrategy)
        │   durum ödeme almaya izin veriyor mu?        (State: çift ödeme engellenir)
        │   PriceCalculator(strategy) → PriceBreakdown  (Strategy: ücret, süre, uygunluk)
        │   PaymentGateway.charge()                     (Adapter)
        │       → KolayPayAdapter / GlobalCardAdapter / FailoverPaymentGateway
        ▼
 order.record_payment() → state.mark_paid() → ReceivedState
        │ accept() / hand_over() / complete() / cancel()   (State)
        ▼
 Order.change_state() → notify(OrderEvent)                 (Observer)
        ├─ Sms/Email/Push/WhatsAppNotifier (Factory Method: create_channel() ile kanal)
        ├─ RestaurantPanel     (aktif siparişler)
        ├─ CourierDispatcher   (kurye ata / serbest bırak / bekleme kuyruğu)
        ├─ RefundHandler       (iptal oranına göre PaymentGateway.refund)
        ├─ AuditLogObserver    (zaman damgalı durum geçmişi)
        └─ AnalyticsObserver   (alınan / teslim / iptal sayıları, ciro)
```

Sepet ekranındaki miktar güncelleme işlemi `ChangeQuantityCommand` ile
gerçekleşir. Arka arkaya duran aynı ürün grubunun adedi 1–50 arasında
değiştirilebilir; diğer gruplar korunur. Değişiklik bir işlem olarak kaydedilir
ve geri alınıp yinelenebilir.

## Kalıp kaldırılırsa ne olur? (gereklilik kontrolü)

- **Builder yok** → 9 parametreli kurucu; kurumsal/bireysel kuralları her çağrı yerinde tekrarlanır, geçersiz sipariş nesnesi oluşabilir.
- **Adapter yok** → `CheckoutService` kuruş/float dönüşümünü, dict/durum kodu yorumlamayı bilmek zorunda kalır; sağlayıcı eklemek ödeme kodunu değiştirir.
- **Decorator yok** → her ekstra kombinasyonu için sınıf ya da `Dish` içinde bayrak listesi + if zinciri. Ekstranın hangi ürüne eklenebileceği (`allowed_categories`) ve tekrar kuralı (`stackable`) da her ekstranın kendi sınıfında durur; `LargePortion` yüzde hesapladığı için sarma sırası fiyatı değiştirir.
- **Strategy yok** → `PriceCalculator` içinde yönteme göre if/elif; yeni teslimat türü çekirdek kodu değiştirir. Ücret, süre ve uygunluk kuralı (`unavailable_reason`: adres zorunluluğu, ekspresin 8 km sınırı) yöntemin kendi sınıfındadır; `CheckoutService` bunları bilmez.
- **State yok** → `Order`'ın her metodunda `if status == ...` kontrolleri; izinli geçişler, iptalde iade oranı ve "ödenmiş siparişten tekrar para çekilmez" kuralı dağınık olur.
- **Command yok** → sepet işlemleri doğrudan listeyi değiştirir; işlemin ne yaptığı saklanmadığı için geri alma her işlem türü için ayrı ayrı yazılmak zorunda kalır. Command'da her işlem kendi `undo()`'sunu bilir, `CartHistory` hangi komut olduğunu bilmeden geri alır.
- **Factory Method yok** → `CustomerNotifier` kanalı kendi içinde `if kanal == ...` ile seçer; yeni kanal (ör. Telegram) bu sınıfı değiştirmeyi gerektirir. Factory Method'da mesaj hazırlama tek yerde kalır, kanalı `create_channel()` ile alt sınıf üretir.
- **Observer yok** → `Order`, SMS, panel, kurye, iade, denetim ve analitik servislerini doğrudan çağırır; her yeni dinleyici `Order`'ı değiştirir.

## Arayüz

`arayuz/` klasörü projeyi tarayıcıdan adım adım kullanmayı sağlar. Arayüz yeni bir kalıp eklemez; her adım projedeki sınıfları çağırır ve kullanılan kalıbın rollerini ekranda gösterir:

| Adım | Ekranda ne var | Kalıp |
|---|---|---|
| 1. Sepet | Ekstralar ürünün etrafına katman katman sarılır; fiyat ve `LargePortion(ExtraCheese(Dish(...)))` zinciri canlı görünür. Hazır menüler `OrderDirector` ile kurulur. Ekleme, çıkarma, miktar güncelleme, temizleme ve hazır menü birer komuttur; "Geri al / Yinele" ve işlem geçmişi `CartHistory`'den gelir. | Decorator, Builder (Director), Command |
| 2. Sipariş bilgileri | Bildirim kanalı (SMS / e-posta / uygulama / WhatsApp) seçilir; seçilen `ConcreteCreator` kendi kanalını `create_channel()` ile üretir. Bireysel/kurumsal builder seçilir; formdan oluşan `.for_customer().add_item()...build()` zinciri gösterilir, kural ihlalleri builder hatası olarak çıkar. | Builder, Factory Method |
| 3. Teslimat | Beş teslimat stratejisi aynı `PriceCalculator` ile hesaplanır; siparişe uymayanlar nedeniyle birlikte pasif görünür. | Strategy |
| 4. Ödeme | KolayPay, GlobalCard veya yedekli ödeme; adaptörün dış servise yaptığı çağrı (kuruş/float, sözlük/durum kodu) adım adım listelenir. | Adapter |
| 5. Takip | Durum makinesi, izinli/izinsiz geçişler, iptalde iade oranı; sağ panelde dinleyicilerin (SMS, restoran, kurye, iade, analitik) canlı tepkileri. | State, Observer |

Demo için GlobalCard limiti 500 TL tutulmuştur: bu tutarın üstünde GlobalCard reddeder, "Yedekli ödeme" KolayPay'e geçer.

**Sunum modu:** Sağ üstteki "▶ Sunum modu" demoyu sıfırlar ve hazır bir senaryoyu tek tuşla oynatır. Her "İleri" (→ / Boşluk) bir adımı kendisi yapar, ilgili yeri vurgular ve alttaki şeritte kalıbın adını ve kısa açıklamasını gösterir. `N` tuşu prova için konuşma notunu açar/kapatır, `Esc` sunumdan çıkar.

### WhatsApp bildirim kanalı

Sipariş bilgileri ekranında WhatsApp seçildiğinde `WhatsAppNotifier` kendi
`WhatsAppChannel` nesnesini üretir. Türkiye cep telefonu numarası +90 biçimine
normalleştirilir; geçersiz numara sipariş oluşturulmadan reddedilir. Bildirim
başlığı ve metni takip ekranında görünür. Bu bir simülasyondur; gerçek mesaj
göndermez ve harici API gerektirmez.

## Testler

| Dosya | Ne test ediliyor |
|---|---|
| `tests/test_menu_and_builder.py` | Decorator, Builder |
| `tests/test_asama1_iyilestirmeler.py` | Builder doğrulamaları, Director, Adapter, yedekli ödeme |
| `tests/test_delivery_and_payment.py` | Strategy, Adapter |
| `tests/test_asama2_iyilestirmeler.py` | Decorator ve Strategy ek senaryoları |
| `tests/test_strategy_decorator_duzeltmeler.py` | Strategy/Decorator kuralları (uygunluk, kategori, tekrar), yeni sınıf eklemenin başka kodu değiştirmemesi |
| `tests/test_state_and_observer.py`, `test_asama3_4_iyilestirmeler.py` | State geçişleri, iade oranları, Observer dinleyicileri, uçtan uca akış |
| `tests/test_command.py` | Command: geri al / yinele, sıra, geçmiş sınırı, arayüzdeki sepet |
| `tests/test_factory_method.py` | Factory Method: her Creator'ın kendi kanalını üretmesi, mesaj biçimleri, adres kontrolü, yeni kanal ekleme, arayüzde kanal seçimi |
| `tests/test_arayuz.py` | Arayüz katmanı ve HTTP uç noktaları (yedekli ödeme, iptalde iade, çift ödeme engeli) |
