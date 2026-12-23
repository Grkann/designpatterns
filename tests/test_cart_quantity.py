import pytest

from arayuz.app import DemoApp
from siparis.cart import (
    AddItemCommand, Cart, CartError, CartHistory, ChangeQuantityCommand,
)
from siparis.menu import ExtraCheese


def test_quantity_changes_group_in_place_and_undo_redo(menu):
    cart, history = Cart(), CartHistory()
    burger, cola = menu["burger"], menu["kola"]
    history.execute(AddItemCommand(cart, cola))
    history.execute(AddItemCommand(cart, burger, 3))
    history.execute(AddItemCommand(cart, cola))
    history.execute(ChangeQuantityCommand(cart, 3, 1))
    assert cart.items == [cola, burger, cola]
    assert history.descriptions()[-1].endswith("3 → 1 adet")
    history.undo()
    assert cart.items == [cola, burger, burger, burger, cola]
    history.redo()
    assert cart.items == [cola, burger, cola]


def test_increase_preserves_decorator_and_separate_groups(menu):
    cart, history = Cart(), CartHistory()
    pizza = ExtraCheese(menu["pizza"])
    cart.add([pizza, pizza, menu["kola"], pizza])
    history.execute(ChangeQuantityCommand(cart, 0, 4))
    assert cart.items[:4] == [pizza] * 4
    assert cart.items[4:] == [menu["kola"], pizza]
    assert all(item is pizza for item in cart.items[:4])
    history.undo()
    assert len(cart.items) == 4


@pytest.mark.parametrize("quantity", [0, -1, 51, 1.5, True, "3", None])
def test_invalid_quantity_does_not_mutate_cart(menu, quantity):
    cart, history = Cart(), CartHistory()
    cart.add([menu["burger"]])
    with pytest.raises(CartError, match="Adet"):
        history.execute(ChangeQuantityCommand(cart, 0, quantity))
    assert len(cart) == 1 and not history.can_undo()


@pytest.mark.parametrize("index", [-1, 2, True, 0.5, "0", None])
def test_invalid_index_does_not_mutate_cart(menu, index):
    cart, history = Cart(), CartHistory()
    cart.add([menu["burger"]])
    with pytest.raises(CartError, match="satır"):
        history.execute(ChangeQuantityCommand(cart, index, 2))
    assert len(cart) == 1 and not history.can_undo()


def test_no_op_preserves_existing_redo(menu):
    cart, history = Cart(), CartHistory()
    history.execute(AddItemCommand(cart, menu["burger"]))
    history.execute(ChangeQuantityCommand(cart, 0, 3))
    history.undo()
    with pytest.raises(CartError, match="aynı"):
        history.execute(ChangeQuantityCommand(cart, 0, 1))
    assert history.can_redo()
    history.redo()
    assert len(cart) == 3


def test_demo_cart_price_and_history_follow_changed_quantity():
    app = DemoApp()
    app.cart_add("burger", ["peynir"], 2)
    before = app.cart_info()
    app.cart_change_quantity(before["lines"][0]["index"], 4)
    after = app.cart_info()
    assert after["count"] == 4 and after["lines"][0]["qty"] == 4
    from decimal import Decimal
    assert Decimal(after["subtotal"]) == 2 * Decimal(before["subtotal"])
    assert "2 → 4" in after["history"][-1]
    app.cart_undo()
    assert app.cart_info()["subtotal"] == before["subtotal"]
    app.cart_redo()
    assert app.cart_info()["subtotal"] == after["subtotal"]
