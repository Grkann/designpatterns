import pytest

from arayuz.app import DemoApp, DemoError
from siparis.checkout import CheckoutService
from siparis.delivery import StandardDelivery
from siparis.external.kolaypay import KolayPayClient
from siparis.notification_channels import (
    NOTIFIERS,
    ChannelError,
    CustomerNotifier,
    EmailChannel,
    EmailNotifier,
    NotificationChannel,
    PushChannel,
    PushNotifier,
    SmsChannel,
    SmsNotifier,
    notifier_for,
)
from siparis.order import Customer
from siparis.payment import KolayPayAdapter


@pytest.fixture
def full_customer():
    return Customer("C-5", "Elif Şahin", "0533 222 33 44", "elif@ornek.com")


def pay_and_accept(order):
    CheckoutService(KolayPayAdapter(KolayPayClient())).checkout(order, StandardDelivery())
    order.accept()


def test_creator_and_product_are_abstract():
    with pytest.raises(TypeError):
        CustomerNotifier()
    with pytest.raises(TypeError):
        NotificationChannel()


def test_each_creator_makes_its_own_channel():
    assert isinstance(SmsNotifier().create_channel(), SmsChannel)
    assert isinstance(EmailNotifier().create_channel(), EmailChannel)
    assert isinstance(PushNotifier().create_channel(), PushChannel)


def test_sms_message(simple_order):
    log = []
    simple_order.attach(SmsNotifier(log.append))
    pay_and_accept(simple_order)
    assert log[0].startswith("[SMS -> 0500 000 00 00] #")
    assert log[1] == "[SMS -> 0500 000 00 00] Siparişiniz hazırlanıyor."


def test_email_message(simple_order, full_customer):
    simple_order.customer = full_customer
    log = []
    simple_order.attach(EmailNotifier(log.append))
    pay_and_accept(simple_order)
    assert log[1] == "[E-posta -> elif@ornek.com] Konu: Hazırlanıyor | Merhaba Elif Şahin. Siparişiniz hazırlanıyor."


def test_push_message(simple_order):
    log = []
    simple_order.attach(PushNotifier(log.append))
    pay_and_accept(simple_order)
    assert log[1] == "[Bildirim -> uygulama:C-T] Hazırlanıyor: Siparişiniz hazırlanıyor."


def test_same_events_same_count_on_every_channel(simple_order, full_customer):
    simple_order.customer = full_customer
    notifiers = [SmsNotifier(lambda m: None), EmailNotifier(lambda m: None), PushNotifier(lambda m: None)]
    for n in notifiers:
        simple_order.attach(n)
    pay_and_accept(simple_order)
    simple_order.cancel("vazgeçti")
    assert [len(n.sent) for n in notifiers] == [3, 3, 3]


def test_email_requires_valid_address():
    with pytest.raises(ChannelError, match="E-posta"):
        EmailNotifier().check(Customer("C-1", "Can", "0544"))
    with pytest.raises(ChannelError):
        EmailNotifier().check(Customer("C-1", "Can", "0544", "adres-yok"))
    EmailNotifier().check(Customer("C-1", "Can", "0544", "can@ornek.com"))


def test_sms_requires_phone():
    with pytest.raises(ChannelError, match="SMS"):
        SmsNotifier().check(Customer("C-1", "Can", "  "))


def test_long_text_is_shortened(full_customer):
    long_text = "x" * 300
    sms = SmsChannel().send(full_customer, "Başlık", long_text)
    push = PushChannel().send(full_customer, "Başlık", long_text)
    assert sms.endswith("…") and len(sms.split("] ", 1)[1]) == SmsChannel.MAX_LENGTH
    assert push.endswith("…") and len(push.split(": ", 1)[1]) == PushChannel.MAX_LENGTH
    assert "x" * 300 in EmailChannel().send(full_customer, "Başlık", long_text)


def test_new_channel_without_changing_creator(simple_order):
    class WhatsAppChannel(NotificationChannel):
        name = "WhatsApp"

        def address(self, customer):
            return customer.phone

        def format(self, customer, title, text):
            return f"[WhatsApp -> {customer.phone}] {text}"

    class WhatsAppNotifier(CustomerNotifier):
        def create_channel(self):
            return WhatsAppChannel()

    log = []
    simple_order.attach(WhatsAppNotifier(log.append))
    pay_and_accept(simple_order)
    assert log[1] == "[WhatsApp -> 0500 000 00 00] Siparişiniz hazırlanıyor."


def test_notifier_for_lookup():
    assert set(NOTIFIERS) == {"sms", "eposta", "uygulama", "whatsapp"}
    assert isinstance(notifier_for("uygulama"), PushNotifier)
    with pytest.raises(ChannelError, match="Bilinmeyen"):
        notifier_for("faks")


def test_demo_app_uses_selected_channel():
    app = DemoApp()
    app.cart_add("burger", [])
    order_id = app.build_order({"name": "Elif", "phone": "0533", "email": "elif@ornek.com",
                                "channel": "eposta", "pickup_only": True})
    assert app.order_info(app.orders[order_id])["channel"] == "E-posta"
    app.checkout(order_id, "gelal", "kolaypay")
    sources = {e["source"] for e in app.events}
    assert "EmailNotifier" in sources and "SmsNotifier" not in sources


def test_demo_app_rejects_missing_email_before_building():
    app = DemoApp()
    app.cart_add("burger", [])
    with pytest.raises(ChannelError):
        app.build_order({"name": "Can", "phone": "0544", "channel": "eposta", "pickup_only": True})
    with pytest.raises(DemoError):
        app.build_order({"name": "Can", "phone": "0544", "channel": "faks", "pickup_only": True})
    assert app.orders == {} and app.cart_info()["count"] == 1
