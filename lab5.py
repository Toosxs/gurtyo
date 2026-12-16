import random

# ==========================================
# Основні налаштування гри
# ==========================================
INGREDIENT_SLOTS = 25
INGREDIENT_STACK_LIMIT = 25

POTION_SLOTS = 10
POTION_STACK_LIMIT = 10

START_GOLD = 50
START_INGREDIENTS = 10
DAILY_INGREDIENTS = 5
TARGET_DEBT = 2000
MAX_DAYS = 30

# ==========================================
# Довідники стихій, основ та рівнів зілля
# ==========================================
ELEMENTS = [
    "Вогняний", "Крижаний", "Земляний", "Вітряний", "Сяючий",
    "Темний", "Живий", "Отруйний", "Містичний", "Кришталевий",
]

ELEMENT_GENITIVE = [
    "вогню", "льоду", "землі", "вітру", "світла",
    "темряви", "життя", "отрути", "містики", "кристала",
]

MATERIALS = [
    "Звіробій", "Полин", "Лишайник", "Мох", "Гриб",
    "Кристал", "Пилок", "Нектар", "Попіл", "Деревій",
    "Васильок", "Хміль", "Щавель", "Дзвоник", "Реп'ях",
    "Очерет", "Мухомор", "Кремінь", "Пісок", "Ячмінь",
]

# Назва рівня, базова ціна, які стихії потрібні (зміщення індексу: кількість)
POTION_TIERS = [
    ("Мале", 15, {0: 2}),
    ("Звичайне", 40, {0: 3}),
    ("Велике", 100, {0: 3, 1: 1}),
    ("Могутнє", 250, {0: 4, 1: 2}),
    ("Легендарне", 600, {0: 5, 1: 2, 5: 1}),
]


def create_ingredients():
    """Створює 200 інгредієнтів (10 стихій x 20 основ)."""
    catalog = {}
    for mat_index, material in enumerate(MATERIALS):
        # Чим рідкісніша основа (кожні 5 позицій), тим вища ціна продажу: від 2 до 5 золота
        sell_price = 2 + (mat_index // 5)
        for elem_index, element_name in enumerate(ELEMENTS):
            full_name = f"{element_name} {material}"
            catalog[full_name] = {
                "element": elem_index,
                "sell_price": sell_price,
            }
    return catalog


def create_recipes():
    """Створює 50 рецептів зілля (10 стихій x 5 рівнів)."""
    recipes = {}
    for elem_index, elem_gen in enumerate(ELEMENT_GENITIVE):
        for tier_name, base_price, offsets in POTION_TIERS:
            potion_name = f"{tier_name} зілля {elem_gen}"

            # Рахуємо, скільки і яких стихій потрібно для рецепта
            required_elements = {}
            for shift, amount in offsets.items():
                target_elem = (elem_index + shift) % len(ELEMENTS)
                required_elements[target_elem] = amount

            recipes[potion_name] = {
                "element": elem_index,
                "base_price": base_price,
                "needs": required_elements,
            }
    return recipes


INGREDIENTS = create_ingredients()
RECIPES = create_recipes()


# ==========================================
# Власний клас помилки та інвентар
# ==========================================
class AlchemyError(Exception):
    """Помилка ігрової логіки (немає місця, бракує ресурсів тощо)."""


class Bag:
    """Універсальний інвентар зі слотами та лімітом предметів в одному слоті."""

    def __init__(self, name, max_slots, max_stack):
        self.name = name
        self.max_slots = max_slots
        self.max_stack = max_stack
        self.slots = []  # Список словників виду {"name": "Назва", "qty": 3}

    def count_item(self, item_name):
        """Рахує загальну кількість конкретного предмета в інвентарі."""
        total = 0
        for slot in self.slots:
            if slot["name"] == item_name:
                total += slot["qty"]
        return total

    def free_space_for(self, item_name):
        """Скільки ще одиниць цього предмета поміститься в інвентар."""
        space_in_existing = 0
        for slot in self.slots:
            if slot["name"] == item_name:
                space_in_existing += self.max_stack - slot["qty"]

        empty_slots = self.max_slots - len(self.slots)
        return space_in_existing + (empty_slots * self.max_stack)

    def add_item(self, item_name, amount=1):
        """Додає предмет: спершу дозаповнює наявні слоти, потім відкриває нові."""
        if self.free_space_for(item_name) < amount:
            raise AlchemyError(f"У «{self.name}» немає місця для: {item_name}")

        remaining = amount

        # 1. Докладаємо в неповні слоти з таким самим предметом
        for slot in self.slots:
            if slot["name"] == item_name and remaining > 0:
                can_put = min(self.max_stack - slot["qty"], remaining)
                slot["qty"] += can_put
                remaining -= can_put

        # 2. Якщо ще залишилося — створюємо нові слоти
        while remaining > 0:
            put_now = min(self.max_stack, remaining)
            self.slots.append({"name": item_name, "qty": put_now})
            remaining -= put_now

    def remove_item(self, item_name, amount=1):
        """Забирає предмет, починаючи з найменших стопок, щоб швидше звільняти слоти."""
        if self.count_item(item_name) < amount:
            raise AlchemyError(f"Не вистачає предмета: {item_name}")

        matching_slots = [slot for slot in self.slots if slot["name"] == item_name]
        matching_slots.sort(key=lambda slot: slot["qty"])

        remaining = amount
        for slot in matching_slots:
            if remaining == 0:
                break
            take = min(slot["qty"], remaining)
            slot["qty"] -= take
            remaining -= take

        # Видаляємо спорожнілі слоти
        self.slots = [slot for slot in self.slots if slot["qty"] > 0]

    def print_contents(self):
        """Виводить вміст інвентарю на екран."""
        print(f"\n--- {self.name} ({len(self.slots)}/{self.max_slots} слотів) ---")
        if not self.slots:
            print("  (порожньо)")
            return

        for index, slot in enumerate(self.slots, start=1):
            print(f"  {index:>2}. {slot['name']} x{slot['qty']}")


# ==========================================
# Допоміжна функція для безпечного вводу
# ==========================================
def read_int(prompt, min_value, max_value, default=None):
    """Просить користувача ввести ціле число в заданому діапазоні."""
    while True:
        user_text = input(prompt).strip()
        if user_text == "" and default is not None:
            return default

        try:
            number = int(user_text)
        except ValueError:
            print(f"  Помилка: введіть ціле число від {min_value} до {max_value}.")
            continue

        if min_value <= number <= max_value:
            return number

        print(f"  Число має бути в межах від {min_value} до {max_value}.")


# ==========================================
# Основний клас гри
# ==========================================
class AlchemyGame:
    def __init__(self):
        self.ingredients_bag = Bag("Сумка інгредієнтів", INGREDIENT_SLOTS, INGREDIENT_STACK_LIMIT)
        self.potions_bag = Bag("Полиця для зілля", POTION_SLOTS, POTION_STACK_LIMIT)
        self.gold = START_GOLD
        self.is_running = True

    def give_random_ingredients(self, count):
        """Видає випадкові інгредієнти та повертає список повідомлень про знахідки."""
        all_names = list(INGREDIENTS.keys())
        report = []

        for _ in range(count):
            picked = random.choice(all_names)
            try:
                self.ingredients_bag.add_item(picked, 1)
                report.append(f"  + Отримано: {picked}")
            except AlchemyError:
                report.append(f"  x Пропало (немає місця): {picked}")

        return report

    def count_elements_in_bag(self):
        """Рахує, скільки інгредієнтів кожної стихії зараз є в сумці."""
        totals = {}
        for slot in self.ingredients_bag.slots:
            elem_id = INGREDIENTS[slot["name"]]["element"]
            totals[elem_id] = totals.get(elem_id, 0) + slot["qty"]
        return totals

    def max_craftable(self, potion_name):
        """Повертає, скільки штук цього зілля можна зварити прямо зараз."""
        available_by_element = self.count_elements_in_bag()
        needs = RECIPES[potion_name]["needs"]

        possible_counts = []
        for elem_id, required_qty in needs.items():
            have_qty = available_by_element.get(elem_id, 0)
            possible_counts.append(have_qty // required_qty)

        return min(possible_counts)

    def brew_potion(self, potion_name, amount):
        """Списує потрібні інгредієнти та додає зварене зілля."""
        if self.max_craftable(potion_name) < amount:
            raise AlchemyError("Недостатньо інгредієнтів для варіння.")
        if self.potions_bag.free_space_for(potion_name) < amount:
            raise AlchemyError("На полиці для зілля бракує вільного місця.")

        needs = RECIPES[potion_name]["needs"]

        for elem_id, qty_per_one in needs.items():
            needed_total = qty_per_one * amount

            # Знаходимо всі слоти потрібної стихії та сортуємо від меншої стопки до більшої
            candidates = []
            for slot in self.ingredients_bag.slots:
                if INGREDIENTS[slot["name"]]["element"] == elem_id:
                    candidates.append((slot["name"], slot["qty"]))
            candidates.sort(key=lambda pair: pair[1])

            for ing_name, stack_qty in candidates:
                if needed_total == 0:
                    break
                take = min(stack_qty, needed_total)
                self.ingredients_bag.remove_item(ing_name, take)
                needed_total -= take

        self.potions_bag.add_item(potion_name, amount)

    def show_recipes(self):
        """Виводить список усіх 50 рецептів із позначкою доступності."""
        print("\n=== Книга рецептів ===")
        for potion_name, info in RECIPES.items():
            status = "✓" if self.max_craftable(potion_name) > 0 else " "
            parts = []
            for elem_id, qty in info["needs"].items():
                parts.append(f"{qty}x {ELEMENTS[elem_id].lower()}")
            recipe_text = " + ".join(parts)
            print(f" [{status}] {potion_name:<27} | ~{info['base_price']:>3} зол. | {recipe_text}")

    def menu_brew(self):
        """Меню вибору та варіння доступних зілль."""
        available = []
        for potion_name in RECIPES:
            max_qty = self.max_craftable(potion_name)
            if max_qty > 0:
                available.append((potion_name, max_qty))

        if not available:
            print("  Зараз немає інгредієнтів на жодне зілля.")
            return

        # Сортуємо від найдорожчих зілль до найдешевших
        available.sort(key=lambda item: RECIPES[item[0]]["base_price"], reverse=True)

        print("\nДоступно для варіння:")
        for index, (potion_name, max_qty) in enumerate(available, start=1):
            base_price = RECIPES[potion_name]["base_price"]
            print(f"  {index}. {potion_name} (базова ціна {base_price} зол., можна до {max_qty} шт.)")

        choice = read_int("Оберіть номер (0 - назад): ", 0, len(available))
        if choice == 0:
            return

        chosen_name, max_qty = available[choice - 1]
        qty = read_int(f"Скільки зварити (1-{max_qty}, Enter = 1): ", 1, max_qty, default=1)
        self.brew_potion(chosen_name, qty)
        print(f"  Успішно зварено: {chosen_name} x{qty}")

    def menu_sell_ingredients(self):
        """Швидкий продаж зайвих інгредієнтів у лавці."""
        self.ingredients_bag.print_contents()
        if not self.ingredients_bag.slots:
            return

        slot_num = read_int("Номер слота для продажу (0 - назад): ", 0, len(self.ingredients_bag.slots))
        if slot_num == 0:
            return

        chosen_slot = self.ingredients_bag.slots[slot_num - 1]
        item_name = chosen_slot["name"]
        available_qty = chosen_slot["qty"]
        unit_price = INGREDIENTS[item_name]["sell_price"]

        qty = read_int(
            f"Скільки продати по {unit_price} зол. (Enter = всі {available_qty}): ",
            1,
            available_qty,
            default=available_qty,
        )
        self.ingredients_bag.remove_item(item_name, qty)
        profit = unit_price * qty
        self.gold += profit
        print(f"  Продано {item_name} x{qty} за +{profit} зол. (Баланс: {self.gold})")

    def run_day_phase(self):
        """Денна фаза: робота в лабораторії."""
        while True:
            print("\nДії: [1] Інвентар  [2] Рецепти  [3] Варити  [4] Продати інгредієнти  [5] На ринок  [0] Вихід")
            action = read_int("Ваш вибір: ", 0, 5)

            try:
                if action == 1:
                    self.ingredients_bag.print_contents()
                    self.potions_bag.print_contents()
                elif action == 2:
                    self.show_recipes()
                elif action == 3:
                    self.menu_brew()
                elif action == 4:
                    self.menu_sell_ingredients()
                elif action == 5:
                    return
                elif action == 0:
                    self.is_running = False
                    return
            except AlchemyError as err:
                print(f"  ! {err}")

    def run_evening_market(self):
        """Вечірній ринок: продаж зварених зілль із коливанням цін."""
        if not self.potions_bag.slots:
            print("\nУвечері на ринок іти ні з чим — полиця для зілля порожня.")
            return

        # З ймовірністю 40% одна зі стихій отримує підвищений попит (x1.8)
        trending_element = None
        if random.random() < 0.4:
            trending_element = random.randrange(len(ELEMENTS))
            print(f"\n📈 Новини ринку: сьогодні шалений попит на зілля {ELEMENT_GENITIVE[trending_element]} (x1.8)!")

        # Формуємо вечірні ціни для кожного зілля
        market_prices = {}
        for potion_name, info in RECIPES.items():
            random_factor = random.uniform(0.8, 1.25)
            demand_bonus = 1.8 if info["element"] == trending_element else 1.0
            market_prices[potion_name] = info["base_price"] * random_factor * demand_bonus

        earned_today = 0

        while self.potions_bag.slots:
            print("\n🏪 ВЕЧІРНІЙ РИНОК (кожна продана пляшка знижує ціну цього виду на 4%)")
            for index, slot in enumerate(self.potions_bag.slots, start=1):
                price_now = round(market_prices[slot["name"]])
                print(f"  {index}. {slot['name']} x{slot['qty']} — {price_now} зол./шт.")

            sell_all_index = len(self.potions_bag.slots) + 1
            print(f"  {sell_all_index}. Продати все")
            print("  0. Завершити торгівлю")

            choice = read_int("Ваш вибір: ", 0, sell_all_index)
            if choice == 0:
                break

            if choice == sell_all_index:
                # Унікальні назви зілль, що є на полиці
                names_to_sell = list(dict.fromkeys(slot["name"] for slot in self.potions_bag.slots))
                for name in names_to_sell:
                    qty = self.potions_bag.count_item(name)
                    earned_today += self._sell_potion_batch(name, qty, market_prices)
            else:
                selected_name = self.potions_bag.slots[choice - 1]["name"]
                total_have = self.potions_bag.count_item(selected_name)
                qty = read_int(
                    f"Скільки продати (Enter = всі {total_have}): ",
                    1,
                    total_have,
                    default=total_have,
                )
                earned_today += self._sell_potion_batch(selected_name, qty, market_prices)

            print(f"  Зароблено за вечір: {earned_today} зол.")

        self.gold += earned_today

    def _sell_potion_batch(self, potion_name, quantity, market_prices):
        """Допоміжний метод: продає певну кількість одного зілля з урахуванням падіння ціни."""
        self.potions_bag.remove_item(potion_name, quantity)
        min_price = RECIPES[potion_name]["base_price"] * 0.4
        batch_profit = 0

        for _ in range(quantity):
            batch_profit += round(market_prices[potion_name])
            # Після кожної проданої пляшки ціна падає на 4%, але не нижче 40% від базової
            market_prices[potion_name] = max(market_prices[potion_name] * 0.96, min_price)

        return batch_profit

    def get_ending_message(self):
        """Повертає фінальний текст залежно від зібраної суми."""
        if self.gold >= TARGET_DEBT * 1.5:
            return f"🏆 ЛЕГЕНДАРНИЙ ФІНАЛ! У тебе {self.gold} золота — борг закрито, ти став придворним алхіміком!"
        if self.gold >= TARGET_DEBT:
            return f"🎉 ПЕРЕМОГА! Зібрано {self.gold} золота — ти викупив свою лабораторію!"
        return f"💀 ПОРАЗКА. Зібрано лише {self.gold}/{TARGET_DEBT} золота — гільдія забрала лабораторію."

    def start(self):
        """Запускає головний цикл гри."""
        print(f"⚗️  Ти алхімік. Збери {TARGET_DEBT} золота за {MAX_DAYS} днів, щоб врятувати лабораторію.")

        starter_log = self.give_random_ingredients(START_INGREDIENTS)
        print("\nСтартовий запас інгредієнтів:")
        print("\n".join(starter_log))

        for day in range(1, MAX_DAYS + 1):
            daily_log = self.give_random_ingredients(DAILY_INGREDIENTS)
            print(f"\n================ ДЕНЬ {day}/{MAX_DAYS} | 💰 {self.gold}/{TARGET_DEBT} зол. ================")
            print("\n".join(daily_log))

            self.run_day_phase()
            if not self.is_running:
                print("Ви вийшли з гри.")
                return

            self.run_evening_market()

            if self.gold >= TARGET_DEBT:
                break

        print("\n" + self.get_ending_message())


if __name__ == "__main__":
    try:
        game = AlchemyGame()
        game.start()
    except (KeyboardInterrupt, EOFError):
        print("\nГру перервано користувачем.")
    except Exception as error:
        print(f"Несподівана помилка ({type(error).__name__}): {error}")
