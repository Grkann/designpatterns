import pytest

from arayuz.app import DemoApp
from siparis.cart import (
    AddItemCommand,
    AddMenuCommand,
    Cart,
    CartCommand,
    CartError,
    CartHistory,
    ClearCartCommand,
    RemoveItemCommand,
)
from siparis.menu import ExtraCheese


@pytest.fixture
def cart():
    return Cart()


@pytest.fixture
def history():
    return CartHistory()


def names(cart):
    return [item.description() for item in cart.items]


def test_command_is_abstract():
    with pytest.raises(TypeError):
        CartCommand()


def test_add_and_undo(cart, history, menu):
    history.execute(AddItemCommand(cart, menu["kola"], 3))
    assert len(cart) == 3
    history.undo()
    assert len(cart) == 0
    history.redo()
    assert len(cart) == 3


def test_remove_puts_item_back_to_same_place(cart, history, menu):
    history.execute(AddItemCommand(cart, menu["burger"]))
    history.execute(AddItemCommand(cart, menu["pizza"]))
    history.execute(AddItemCommand(cart, menu["kola"]))
    history.execute(RemoveItemCommand(cart, 1))
    assert names(cart) == ["Klasik Burger", "Kola"]
    history.undo()
    assert names(cart) == ["Klasik Burger", "Margarita Pizza", "Kola"]


def test_clear_and_undo(cart, history, menu):
    history.execute(AddItemCommand(cart, ExtraCheese(menu["pizza"]), 2))
    history.execute(ClearCartCommand(cart))
    assert len(cart) == 0
    history.undo()
    assert names(cart) == ["Margarita Pizza + ekstra peynir"] * 2


def test_add_menu_is_one_step(cart, history, menu):
    history.execute(AddMenuCommand(cart, "Öğrenci menüsü", [menu["burger"], menu["patates"], menu["ayran"]]))
    assert len(cart) == 3
    history.undo()
    assert len(cart) == 0


def test_undo_in_reverse_order(cart, history, menu):
    history.execute(AddItemCommand(cart, menu["burger"]))
    history.execute(AddItemCommand(cart, menu["kola"], 2))
    history.execute(RemoveItemCommand(cart, 0))
    history.undo()
    history.undo()
    assert names(cart) == ["Klasik Burger"]


def test_new_command_clears_redo(cart, history, menu):
    history.execute(AddItemCommand(cart, menu["burger"]))
    history.undo()
    assert history.can_redo()
    history.execute(AddItemCommand(cart, menu["kola"]))
    assert not history.can_redo()
    with pytest.raises(CartError):
        history.redo()


def test_empty_history_errors(history):
    with pytest.raises(CartError, match="Geri alınacak"):
        history.undo()
    with pytest.raises(CartError, match="Yinelenecek"):
        history.redo()


def test_invalid_commands(cart, menu):
    with pytest.raises(CartError):
        AddItemCommand(cart, menu["kola"], 0)
    with pytest.raises(CartError):
        RemoveItemCommand(cart, 5).execute()


def test_history_limit(cart, menu):
    history = CartHistory(limit=3)
    for _ in range(5):
        history.execute(AddItemCommand(cart, menu["kola"]))
    assert len(history.descriptions()) == 3
    history.undo()
    history.undo()
    history.undo()
    assert len(cart) == 2
    assert not history.can_undo()


def test_demo_app_undo_redo_and_build_resets_history():
    app = DemoApp()
    app.cart_add("burger", ["peynir"], 2)
    app.cart_preset("ogrenci")
    app.cart_remove(0)
    app.cart_clear()
    info = app.cart_info()
    assert info["count"] == 0 and info["can_undo"] and not info["can_redo"]

    app.cart_undo()
    app.cart_undo()
    assert app.cart_info()["count"] == 5
    app.cart_redo()
    assert app.cart_info()["count"] == 4
    assert len(app.cart_info()["history"]) == 3

    app.build_order({"name": "Can", "phone": "0544", "pickup_only": True})
    info = app.cart_info()
    assert info["count"] == 0 and not info["can_undo"] and not info["can_redo"]
