# Command
# Command: CartCommand
# ConcreteCommand: AddItemCommand, AddMenuCommand, RemoveItemCommand, ClearCartCommand, ChangeQuantityCommand
# Receiver: Cart
# Invoker: CartHistory
# Client: arayuz/app.py (DemoApp), main.py

from abc import ABC, abstractmethod


class CartError(ValueError):
    pass


class Cart:
    def __init__(self):
        self.items = []

    def add(self, items):
        self.items.extend(items)

    def remove_last(self, count):
        del self.items[len(self.items) - count:]

    def remove_at(self, index):
        if index < 0 or index >= len(self.items):
            raise CartError("Sepette böyle bir satır yok.")
        return self.items.pop(index)

    def insert_at(self, index, item):
        self.items.insert(index, item)

    def replace_all(self, items):
        self.items = list(items)

    def group_bounds(self, index):
        """Arayüzle aynı şekilde, arka arkaya duran aynı nesneleri grupla."""
        if type(index) is not int or not 0 <= index < len(self.items):
            raise CartError("Sepette böyle bir satır yok.")
        item = self.items[index]
        start, stop = index, index + 1
        while start > 0 and self.items[start - 1] is item:
            start -= 1
        while stop < len(self.items) and self.items[stop] is item:
            stop += 1
        return start, stop

    def replace_group(self, start, stop, item, quantity):
        self.items[start:stop] = [item] * quantity

    def __len__(self):
        return len(self.items)


class CartCommand(ABC):
    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def undo(self):
        pass

    @abstractmethod
    def description(self):
        pass


class AddItemCommand(CartCommand):
    def __init__(self, cart, item, quantity=1):
        if quantity < 1:
            raise CartError("Adet en az 1 olmalı.")
        self.cart = cart
        self.item = item
        self.quantity = quantity

    def execute(self):
        self.cart.add([self.item] * self.quantity)

    def undo(self):
        self.cart.remove_last(self.quantity)

    def description(self):
        return f"{self.quantity}× {self.item.description()} eklendi"


class AddMenuCommand(CartCommand):
    def __init__(self, cart, menu_name, items):
        self.cart = cart
        self.menu_name = menu_name
        self.items = list(items)

    def execute(self):
        self.cart.add(self.items)

    def undo(self):
        self.cart.remove_last(len(self.items))

    def description(self):
        return f"{self.menu_name} eklendi ({len(self.items)} ürün)"


class RemoveItemCommand(CartCommand):
    def __init__(self, cart, index):
        self.cart = cart
        self.index = index
        self.removed = None

    def execute(self):
        self.removed = self.cart.remove_at(self.index)

    def undo(self):
        self.cart.insert_at(self.index, self.removed)

    def description(self):
        name = self.removed.description() if self.removed else "ürün"
        return f"{name} çıkarıldı"


class ChangeQuantityCommand(CartCommand):
    MAX_QUANTITY = 50

    def __init__(self, cart, index, quantity):
        if type(quantity) is not int or not 1 <= quantity <= self.MAX_QUANTITY:
            raise CartError("Adet 1 ile 50 arasında tam sayı olmalı.")
        self.cart = cart
        self.index = index
        self.quantity = quantity
        self.start = None
        self.previous_quantity = None
        self.item = None

    def execute(self):
        start, stop = self.cart.group_bounds(self.index)
        previous_quantity = stop - start
        if previous_quantity == self.quantity:
            raise CartError("Adet zaten aynı.")
        self.start = start
        self.previous_quantity = previous_quantity
        self.item = self.cart.items[start]
        self.cart.replace_group(start, stop, self.item, self.quantity)

    def undo(self):
        if self.start is None:
            raise CartError("Henüz uygulanmamış işlem geri alınamaz.")
        self.cart.replace_group(self.start, self.start + self.quantity,
                                self.item, self.previous_quantity)

    def description(self):
        return f"{self.item.description()}: {self.previous_quantity} → {self.quantity} adet"


class ClearCartCommand(CartCommand):
    def __init__(self, cart):
        self.cart = cart
        self.backup = []

    def execute(self):
        self.backup = list(self.cart.items)
        self.cart.replace_all([])

    def undo(self):
        self.cart.replace_all(self.backup)

    def description(self):
        return f"Sepet temizlendi ({len(self.backup)} ürün)"


class CartHistory:
    def __init__(self, limit=20):
        self.limit = limit
        self.done = []
        self.undone = []

    def execute(self, command):
        command.execute()
        self.done.append(command)
        if len(self.done) > self.limit:
            self.done.pop(0)
        self.undone.clear()

    def undo(self):
        if not self.done:
            raise CartError("Geri alınacak işlem yok.")
        command = self.done.pop()
        command.undo()
        self.undone.append(command)
        return command

    def redo(self):
        if not self.undone:
            raise CartError("Yinelenecek işlem yok.")
        command = self.undone.pop()
        command.execute()
        self.done.append(command)
        return command

    def can_undo(self):
        return len(self.done) > 0

    def can_redo(self):
        return len(self.undone) > 0

    def clear(self):
        self.done.clear()
        self.undone.clear()

    def descriptions(self):
        return [c.description() for c in self.done]
