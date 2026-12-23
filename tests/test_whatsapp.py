import pytest

from arayuz.app import DemoApp
from siparis.checkout import CheckoutService
from siparis.delivery import StandardDelivery
from siparis.external.kolaypay import KolayPayClient
from siparis.notification_channels import (
    ChannelError, NotificationChannel, WhatsAppChannel, WhatsAppNotifier, notifier_for,
)
from siparis.order import Customer
from siparis.payment import KolayPayAdapter


@pytest.mark.parametrize("phone", [
    "0533 222 33 44", "+90 (533) 222-33-44",
    "00905332223344", "905332223344", "5332223344",
])
def test_whatsapp_normalizes_turkish_mobile(phone):
    customer = Customer("C-1", "Elif", phone)
    assert WhatsAppChannel().address(customer) == "+905332223344"
    assert WhatsAppChannel().send(customer, "Başlık", "Metin") == (
        "[WhatsApp -> +905332223344] Başlık: Metin"
    )


@pytest.mark.parametrize("phone", [
    "", "0533", "02122223344", "+445332223344",
    "0533abc3344", "++905332223344", "053322233444", None, 5332223344,
])
def test_whatsapp_invalid_number(phone):
    with pytest.raises(ChannelError, match="WhatsApp"):
        WhatsAppNotifier().check(Customer("C-1", "Elif", phone))


def test_factory_returns_independent_channel_objects():
    first = notifier_for("whatsapp")
    second = notifier_for("whatsapp")
    assert isinstance(first, WhatsAppNotifier)
    assert isinstance(first.channel, NotificationChannel)
    assert isinstance(first.channel, WhatsAppChannel)
    assert first.channel is not second.channel
    assert first.sent is not second.sent


def test_whatsapp_observes_payment_acceptance_and_cancellation(simple_order):
    log = []
    notifier = WhatsAppNotifier(log.append)
    simple_order.attach(notifier)
    CheckoutService(KolayPayAdapter(KolayPayClient())).checkout(simple_order, StandardDelivery())
    simple_order.accept()
    simple_order.cancel("Vazgeçildi")
    assert len(log) == 3
    assert log[0].startswith("[WhatsApp -> +905000000000] Sipariş alındı:")
    assert log[1].endswith("Hazırlanıyor: Siparişiniz hazırlanıyor.")
    assert log[2].endswith("İptal: Siparişiniz iptal edildi (Vazgeçildi).")
    assert notifier.sent == log


def test_whatsapp_channel_available_and_used_in_ui():
    app = DemoApp()
    channels = {channel["key"]: channel for channel in app.catalog_info()["channels"]}
    assert channels["whatsapp"]["cls"] == "WhatsAppNotifier"
    assert channels["whatsapp"]["name"] == "WhatsApp"
    app.cart_add("burger", [])
    order_id = app.build_order({
        "name": "Elif", "phone": "0533 222 33 44",
        "channel": "whatsapp", "pickup_only": True,
    })
    assert app.order_info(app.orders[order_id])["channel"] == "WhatsApp"
    app.checkout(order_id, "gelal", "kolaypay")
    assert any(event["source"] == "WhatsAppNotifier" for event in app.events)


def test_invalid_whatsapp_preserves_cart_and_history():
    app = DemoApp()
    app.cart_add("burger", ["peynir"], 2)
    before = app.cart_info()
    with pytest.raises(ChannelError):
        app.build_order({
            "name": "Elif", "phone": "123", "channel": "whatsapp",
            "pickup_only": True,
        })
    assert app.orders == {}
    assert app.cart_info() == before


def test_whatsapp_pickup_order_lifecycle():
    app = DemoApp()
    app.cart_add("burger", [])
    order_id = app.build_order({
        "name": "Elif", "phone": "+90 (533) 222-33-44",
        "channel": "whatsapp", "pickup_only": True,
    })
    app.checkout(order_id, "gelal", "kolaypay")
    app.action(order_id, "accept")
    app.action(order_id, "hand_over")
    app.action(order_id, "complete")
    notifications = [event for event in app.events if event["source"] == "WhatsAppNotifier"]
    assert len(notifications) == 4
    assert app.order_info(app.orders[order_id])["state"] == "TESLİM EDİLDİ"


def test_whatsapp_validation_does_not_modify_customer():
    customer = Customer("C-1", "Elif", "0533 222 33 44")
    original = customer.phone
    channel = WhatsAppChannel()
    channel.check(customer)
    assert channel.address(customer) == "+905332223344"
    assert customer.phone == original
