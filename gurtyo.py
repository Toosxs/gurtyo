usernames = ["me", "you", "tsundere", "mommy"]
passwords = ["666", "1488", "911", "777"]
grades = [
    [9,5,10,8],
    [11,7,9,8],
    [9,6,9,12],
    [2,2,2,6]
]

login = input("Login: ")

if login not in usernames:
    print("LOGIN incorrect nooob try again loserrr")
    exit()

b = usernames.index(login)

password = input("Password: ")

if password != passwords[b]:
    print("PASSWORD incorrect nooob try again")
    exit()

print("Grades yooo ", grades[b])

verity = 0
unverity = 0

for grade in grades[b]:
    if grade >= 6:
        verity += 1
    else:
        unverity += 1

print("Verity's: ", verity)
print("Unverity's: ", unverity)

print("so it means that", verity, "/", unverity)

if verity > unverity:
    print("Verity's wins lets gooo")
else:
    print("Unverity's wins ggs Kshanovskiy will kill you")