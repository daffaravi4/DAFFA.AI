from brain import ask_ai


print("================================")
print("        DAFFA AI - TEST")
print("================================")
print()


while True:
    user_input = input("Daffa > ")

    if user_input.lower() in ["exit", "quit", "keluar"]:
        print("DAFFA AI > Sampai jumpa!")
        break

    if not user_input.strip():
        continue

    result = ask_ai(user_input)

    print("\nDAFFA AI >")
    print(result)
    print()