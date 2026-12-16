products = [
    ["iphone 18 pro max 2 tb cherry color", 50000, 100],
    ["macbook pro", 60000, 50],
    ["cocacola", 70, 500],
    ["iphone duo", 120000, 200]
]

Player = {
    "Name": "",
    "UAH": 100000
}

ADMIN_LOGIN = "yo"
ADMIN_PASSWORD = "12345"

cart = []

Bought_Items = []

price_format = lambda price: f"{price:.2f} UAH"


def catalog():
    print("\n--- CATALOG ---")

    for i in range(len(products)):
        print(
            i + 1,
            products[i][0] + ", -",
            products[i][2],
            "quantity -",
            price_format(products[i][1])
        )


def show_cart():
    print("\n--- CART ---")

    if len(cart) == 0:
        print("Cart empty")
        return

    total = 0

    for item in cart:
        name = item[0]
        price = item[1]
        quantity = item[2]

        print(name, "-", quantity, "quantity")

        total += price * quantity

    print("In total:", price_format(total))


def show_bought_items():
    print("\n--- BOUGHT ITEMS ---")
    print("--- ACCOUNT:", Player["Name"], "---")

    if len(Bought_Items) == 0:
        print("You haven't bought anything yet, noob")
        return

    for item in Bought_Items:
        name = item[0]
        price = item[1]
        quantity = item[2]

        print(name + ", -", quantity, "quantity -", price_format(price * quantity))


def add():
    catalog()

    number = int(input("Item Number: "))
    quantity = int(input("Quantity: "))

    if number < 1 or number > len(products):
        print("Wrong item number")
        return

    product = products[number - 1]

    if quantity <= 0:
        print("Wrong quantity")
        return

    if quantity <= product[2]:
        product[2] -= quantity

        cart.append([
            product[0],
            product[1],
            quantity
        ])

        print("Item added")
    else:
        print("Out of stock")


def remove():
    show_cart()

    if len(cart) == 0:
        return

    number = int(input("Item Number: "))

    if number < 1 or number > len(cart):
        print("Wrong number")
        return

    item = cart[number - 1]

    for product in products:
        if item[0] == product[0]:
            product[2] += item[2]

    cart.pop(number - 1)

    print("Item removed")


def buy():
    if len(cart) == 0:
        print("Cart empty")
        return

    show_cart()

    total = 0

    for item in cart:
        total += item[1] * item[2]

    print("Your money:", price_format(Player["UAH"]))

    if total > Player["UAH"]:
        print("Not enough money, noob")
        return

    answer = input("Buy? yes/nope: ")

    if answer == "yes":
        Player["UAH"] -= total

        for item in cart:
            Bought_Items.append([
                item[0],
                item[1],
                item[2]
            ])

        cart.clear()
        print("yo you really bought something?")
        print("Money left:", price_format(Player["UAH"]))
    else:
        for item in cart:
            for product in products:
                if item[0] == product[0]:
                    product[2] += item[2]

        cart.clear()

        print("Purchase cancelled")
        print("Items returned to stock")


# ADD MONEY IDK
def add_money():
    money = int(input("How much money do you want to add? "))

    if money > 0:
        Player["UAH"] += money
        print("Money Added")
        print("Your money:", price_format(Player["UAH"]))
    else:
        print("You must add more than 0")


def admin():
    login = input("Login: ")
    password = input("Password: ")

    if login == ADMIN_LOGIN and password == ADMIN_PASSWORD:
        print("\n--- ADMIN ---")

        for product in products:
            print(
                product[0],
                "-",
                product[2],
                "quantity"
            )
    else:
        print("Wrong login or password")


def main():
    Player["Name"] = input("What's your name?: ")
    print("Hi,", Player["Name"])

    while True:
        print("\n--- SHOP ---")
        print(price_format(Player["UAH"]))

        print("\n1 - Catalog")
        print("2 - Add to cart")
        print("3 - Cart")
        print("4 - Remove from cart")
        print("5 - Buy")
        print("6 - Bought Items")
        print("7 - Add money")
        print("8 - Admin")
        print("0 - Exit")

        choice = input("Вибір: ")

        if choice == "1":
            catalog()

        elif choice == "2":
            add()

        elif choice == "3":
            show_cart()

        elif choice == "4":
            remove()

        elif choice == "5":
            buy()

        elif choice == "6":
            show_bought_items()

        elif choice == "7":
            add_money()

        elif choice == "8":
            admin()

        elif choice == "0":
            print("bye noob")
            break

        else:
            print("wth? what did you send bro")
            
if __name__ == "__main__":
    main()
