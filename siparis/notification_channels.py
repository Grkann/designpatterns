# Factory Method
# Creator: CustomerNotifier
# ConcreteCreator: SmsNotifier, EmailNotifier, PushNotifier, WhatsAppNotifier
# Product: NotificationChannel
# ConcreteProduct: SmsChannel, EmailChannel, PushChannel, WhatsAppChannel

from abc import ABC, abstractmethod
import re

from .money import fmt
from .notifications import OrderObserver
from .order_state import (
    CancelledState,
    DeliveredState,
    OnTheWayState,
    PreparingState,
    ReadyForPickupState,
    ReceivedState,
)


class ChannelError(ValueError):
    pass


class NotificationChannel(ABC):
    name = ""

    @abstractmethod
    def address(self, customer):
        pass

    @abstractmethod
    def format(self, customer, title, text):
        pass

    def check(self, customer):
        if not self.address(customer):
            raise ChannelError(f"{self.name} için müşterinin iletişim bilgisi eksik.")

    def send(self, customer, title, text):
        self.check(customer)
        return self.format(customer, title, text)


class SmsChannel(NotificationChannel):
    name = "SMS"
    MAX_LENGTH = 160

    def address(self, customer):
        return customer.phone.strip()

    def format(self, customer, title, text):
        if len(text) > self.MAX_LENGTH:
            text = text[: self.MAX_LENGTH - 1] + "…"
        return f"[SMS -> {self.address(customer)}] {text}"


class EmailChannel(NotificationChannel):
    name = "E-posta"

    def address(self, customer):
        email = customer.email.strip()
        if "@" not in email:
            return ""
        return email

    def format(self, customer, title, text):
        return f"[E-posta -> {self.address(customer)}] Konu: {title} | Merhaba {customer.name}. {text}"


class PushChannel(NotificationChannel):
    name = "Uygulama bildirimi"
    MAX_LENGTH = 100

    def address(self, customer):
        return customer.id

    def format(self, customer, title, text):
        if len(text) > self.MAX_LENGTH:
            text = text[: self.MAX_LENGTH - 1] + "…"
        return f"[Bildirim -> uygulama:{self.address(customer)}] {title}: {text}"


class WhatsAppChannel(NotificationChannel):
    """Türkiye cep telefonu numaralarına yönelik bildirim simülasyonu."""
    name = "WhatsApp"

    def address(self, customer):
        if not isinstance(customer.phone, str):
            return ""
        raw = customer.phone.strip()
        if not re.fullmatch(r"[+0-9 ()-]+", raw):
            return ""
        compact = re.sub(r"[ ()-]", "", raw)
        if compact.startswith("+90"):
            local = compact[3:]
        elif compact.startswith("0090"):
            local = compact[4:]
        elif compact.startswith("90"):
            local = compact[2:]
        elif compact.startswith("0"):
            local = compact[1:]
        else:
            local = compact
        if not re.fullmatch(r"5[0-9]{9}", local):
            return ""
        return "+90" + local

    def check(self, customer):
        if not self.address(customer):
            raise ChannelError("WhatsApp için geçerli bir Türkiye cep telefonu numarası girin.")

    def format(self, customer, title, text):
        return f"[WhatsApp -> {self.address(customer)}] {title}: {text}"


class CustomerNotifier(OrderObserver, ABC):
    def __init__(self, output=print):
        self.output = output
        self.channel = self.create_channel()
        self.sent = []

    @abstractmethod
    def create_channel(self):
        pass

    def check(self, customer):
        self.channel.check(customer)

    def update(self, event):
        message = self.build_message(event)
        if message is None:
            return
        title, text = message
        result = self.channel.send(event.order.customer, title, text)
        self.sent.append(result)
        self.output(result)

    def build_message(self, event):
        order = event.order
        state = event.new_state
        if isinstance(state, ReceivedState):
            return "Sipariş alındı", f"#{order.id} numaralı siparişiniz alındı. Tutar: {fmt(order.paid_amount)}"
        if isinstance(state, PreparingState):
            return "Hazırlanıyor", "Siparişiniz hazırlanıyor."
        if isinstance(state, OnTheWayState):
            return "Yolda", f"Siparişiniz yola çıktı. Tahmini süre: {order.price.estimated_minutes} dk."
        if isinstance(state, ReadyForPickupState):
            return "Hazır", "Siparişiniz hazır, restorandan teslim alabilirsiniz."
        if isinstance(state, DeliveredState):
            return "Teslim edildi", "Afiyet olsun! Siparişiniz teslim edildi."
        if isinstance(state, CancelledState):
            return "İptal", f"Siparişiniz iptal edildi ({state.reason})."
        return None


class SmsNotifier(CustomerNotifier):
    def create_channel(self):
        return SmsChannel()


class EmailNotifier(CustomerNotifier):
    def create_channel(self):
        return EmailChannel()


class PushNotifier(CustomerNotifier):
    def create_channel(self):
        return PushChannel()


class WhatsAppNotifier(CustomerNotifier):
    def create_channel(self):
        return WhatsAppChannel()


NOTIFIERS = {
    "sms": SmsNotifier,
    "eposta": EmailNotifier,
    "uygulama": PushNotifier,
    "whatsapp": WhatsAppNotifier,
}


def notifier_for(key, output=print):
    if key not in NOTIFIERS:
        raise ChannelError(f"Bilinmeyen bildirim kanalı: {key}")
    return NOTIFIERS[key](output=output)
