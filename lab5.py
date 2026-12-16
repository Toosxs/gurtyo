import math
import random

# Налаштування гри
DEBT = 2000
MAX_DAYS = 30
START_GOLD = 50

ELEMENTS = [
    "Вогняний", "Крижаний", "Земляний", "Вітряний", "Сяючий",
    "Темний", "Живий", "Отруйний", "Містичний", "Кришталевий",
]
ELEMENTS_OF = [
    "вогню", "льоду", "землі", "вітру", "світла",
    "темряви", "життя", "отрути", "містики", "кристала",
]
PLANTS = [
    "Звіробій", "Полин", "Лишайник", "Мох", "Гриб",
    "Кристал", "Пилок", "Нектар", "Попіл", "Деревій",
    "Васильок", "Хміль", "Щавель", "Дзвоник", "Реп'ях",
    "Очерет", "Мухомор", "Кремінь", "Пісок", "Ячмінь",
]
TIERS = [
    ("Мале", 15, {0: 2}),
    ("Звичайне", 40, {0: 3}),
    ("Велике", 100, {0: 3, 1: 1}),
    ("Могутнє", 250, {0: 4, 1: 2}),
    ("Легендарне", 600, {0: 5, 1: 2, 5: 1}),
]

# 200 інгредієнтів: назва -> стихія та ціна продажу
INGREDIENTS = {}
for i, plant in enumerate(PLANTS):
    for elem_id, elem_name in enumerate(ELEMENTS):
        INGREDIENTS[f"{elem_name} {plant}"] = {"elem": elem_id, "price": 2 + i // 5}

# 50 рецептів: назва -> стихія, базова ціна та потрібні стихії
RECIPES = {}
for elem_id, elem_of in enumerate(ELEMENTS_OF):
    for tier, price, offsets in TIERS:
        need = {(elem_id + shift) % 10: qty for shift, qty in offsets.items()}
        RECIPES[f"{tier} зілля {elem_of}"] = {"elem": elem_id, "price": price, "need": need}


class Storage:
    """Простий інвентар: зберігає предмети як словник {назва: кількість}."""

    def __init__(self, title, max_slots, stack_size):
        self.title = title
        self.max_slots = max_slots
        self.stack_size = stack_size
        self.items = {}

    def used_slots(self):
        return sum(math.ceil(qty / self.stack_size) for qty in self.items.values())

    def can_fit(self, name, qty):
        old_qty = self.items.get(name, 0)
        old_slots = math.ceil(old_qty / self.stack_size)
        new_slots = math.ceil((old_qty + qty) / self.stack_size)
        return self.used_slots() - old_slots + new_slots <= self.max_slots

    def add(self, name, qty=1):
        if not self.can_fit(name, qty):
            return False
        self.items[name] = self.items.get(name, 0) + qty
        return True

    def take(self, name, qty=1):
        if self.items.get(name, 0) < qty:
            return False
        self.items[name] -= qty
        if self.items[name] == 0:
            del self.items[name]
        return True

    def show(self):
        print(f"\n[{self.title}: {self.used_slots()}/{self.max_slots} слотів]")
        if not self.items:
            print("  (порожньо)")
            return
        for i, (name, qty) in enumerate(self.items.items(), 1):
            print(f"  {i:>2}. {name} x{qty}")


def ask_int(text, min_val, max_val, default=None):
    """Безпечно зчитує ціле число в межах [min_val, max_val]."""
    while True:
        raw = input(text).strip()
        if raw == "" and default is not None:
            return default
        try:
            num = int(raw)
            if min_val <= num <= max_val:
                return num
        except ValueError:
            pass
        print(f"  Введіть число від {min_val} до {max_val}.")


def give_loot(bag, count):
    """Видає випадкові інгредієнти."""
    all_names = list(INGREDIENTS)
    for _ in range(count):
        item = random.choice(all_names)
        if bag.add(item):
            print(f"  + {item}")
        else:
            print(f"  x {item} (немає місця)")


def max_brew(bag, recipe_name):
    """Рахує, скільки штук цього зілля можна зварити з наявних інгредієнтів."""
    by_elem = {}
    for name, qty in bag.items.items():
        elem = INGREDIENTS[name]["elem"]
        by_elem[elem] = by_elem.get(elem, 0) + qty

    need = RECIPES[recipe_name]["need"]
    return min(by_elem.get(elem, 0) // req for elem, req in need.items())


def craft_potion(ing_bag, pot_bag, recipe_name, count):
    """Варить зілля та списує інгредієнти потрібних стихій."""
    if max_brew(ing_bag, recipe_name) < count:
        print("  Не вистачає інгредієнтів.")
        return
    if not pot_bag.can_fit(recipe_name, count):
        print("  Немає місця на полиці для зілля.")
        return

    for elem, per_one in RECIPES[recipe_name]["need"].items():
        left = per_one * count
        # Беремо спершу ті інгредієнти, яких найменше, щоб швидше звільняти слоти
        matching = [
            (name, qty) for name, qty in ing_bag.items.items()
            if INGREDIENTS[name]["elem"] == elem
        ]
        matching.sort(key=lambda pair: pair[1])

        for name, qty in matching:
            used = min(qty, left)
            ing_bag.take(name, used)
            left -= used
            if left == 0:
                break

    pot_bag.add(recipe_name, count)
    print(f"  Зварено: {recipe_name} x{count}")


def day_actions(ing_bag, pot_bag, gold):
    """Денне меню в лабораторії. Повертає (оновлене золото, чи продовжувати гру)."""
    while True:
        print("\n1. Інвентар | 2. Рецепти | 3. Варити | 4. Продати інгредієнти | 5. На ринок | 0. Вихід")
        cmd = ask_int("> ", 0, 5)

        if cmd == 1:
            ing_bag.show()
            pot_bag.show()

        elif cmd == 2:
            for name, data in RECIPES.items():
                mark = "✓" if max_brew(ing_bag, name) > 0 else " "
                parts = [f"{qty}x {ELEMENTS[e].lower()}" for e, qty in data["need"].items()]
                print(f" [{mark}] {name:<27} {data['price']:>3} зол. | {' + '.join(parts)}")

        elif cmd == 3:
            ready = []
            for name in RECIPES:
                limit = max_brew(ing_bag, name)
                if limit > 0:
                    ready.append((name, limit))
            ready.sort(key=lambda pair: RECIPES[pair[0]]["price"], reverse=True)

            if not ready:
                print("  Нічого не можна зварити.")
                continue

            for i, (name, limit) in enumerate(ready, 1):
                print(f"  {i}. {name} (до {limit} шт.)")
            pick = ask_int("Номер (0 - назад): ", 0, len(ready))
            if pick > 0:
                name, limit = ready[pick - 1]
                qty = ask_int(f"Скільки (1-{limit}, Enter=1): ", 1, limit, default=1)
                craft_potion(ing_bag, pot_bag, name, qty)

        elif cmd == 4:
            ing_bag.show()
            names = list(ing_bag.items)
            if not names:
                continue
            pick = ask_int("Номер (0 - назад): ", 0, len(names))
            if pick > 0:
                name = names[pick - 1]
                have = ing_bag.items[name]
                qty = ask_int(f"Скільки (Enter={have}): ", 1, have, default=have)
                ing_bag.take(name, qty)
                earned = INGREDIENTS[name]["price"] * qty
                gold += earned
                print(f"  Продано за +{earned} зол. (Баланс: {gold})")

        elif cmd == 5:
            return gold, True

        elif cmd == 0:
            return gold, False


def evening_market(pot_bag):
    """Вечірній продаж зілля. Повертає виручку за вечір."""
    if not pot_bag.items:
        return 0

    trend = random.randrange(10) if random.random() < 0.4 else None
    if trend is not None:
        print(f"\n📈 Попит на зілля {ELEMENTS_OF[trend]} зріс (x1.8)!")

    prices = {}
    for name, data in RECIPES.items():
        bonus = 1.8 if data["elem"] == trend else 1.0
        prices[name] = data["price"] * random.uniform(0.8, 1.25) * bonus

    earned = 0
    while pot_bag.items:
        names = list(pot_bag.items)
        print("\n🏪 РИНОК (-4% до ціни після кожної проданої пляшки)")
        for i, name in enumerate(names, 1):
            print(f"  {i}. {name} x{pot_bag.items[name]} — {round(prices[name])} зол.")
        sell_all = len(names) + 1
        print(f"  {sell_all}. Продати все   0. Піти з ринку")

        pick = ask_int("> ", 0, sell_all)
        if pick == 0:
            break

        selected = names if pick == sell_all else [names[pick - 1]]
        for name in selected:
            have = pot_bag.items[name]
            qty = have if pick == sell_all else ask_int(f"Скільки (Enter={have}): ", 1, have, default=have)
            pot_bag.take(name, qty)
            min_price = RECIPES[name]["price"] * 0.4
            for _ in range(qty):
                earned += round(prices[name])
                prices[name] = max(prices[name] * 0.96, min_price)
        print(f"  Виручка: {earned} зол.")

    return earned


def main():
    ing_bag = Storage("Інгредієнти", max_slots=25, stack_size=25)
    pot_bag = Storage("Зілля", max_slots=10, stack_size=10)
    gold = START_GOLD

    print(f"⚗️  Ти алхімік. Збери {DEBT} золота за {MAX_DAYS} днів!")
    print("Стартові інгредієнти:")
    give_loot(ing_bag, 10)

    for day in range(1, MAX_DAYS + 1):
        print(f"\n===== ДЕНЬ {day}/{MAX_DAYS} | 💰 {gold}/{DEBT} =====")
        give_loot(ing_bag, 5)

        gold, keep_playing = day_actions(ing_bag, pot_bag, gold)
        if not keep_playing:
            print("Вихід із гри.")
            return

        gold += evening_market(pot_bag)
        if gold >= DEBT:
            break

    if gold >= DEBT * 1.5:
        print(f"\n🏆 ЛЕГЕНДА! {gold} золота — ти став придворним алхіміком!")
    elif gold >= DEBT:
        print(f"\n🎉 ПЕРЕМОГА! {gold} золота — лабораторія знову твоя!")
    else:
        print(f"\n💀 ПОРАЗКА. {gold}/{DEBT} золота — гільдія забрала лабораторію.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nГру перервано.")
