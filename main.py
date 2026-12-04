import base64
import random 
import string

class Bank:
    database = "data.json"
    data = []
    try: 
        with open("data.json","r") as fs:
            data = json.loads(fs.read())

    except Exception as err:
        print(f"An error occured as {err}")

    @classmethod
    def __update(cls):
        with open("data.json", "w") as fs:
            fs.write(json.dumps(Bank.data))

    def __generate_accountno():
        digits = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("!@#$%^&*()",k=2)
        id = digits + alpha + special
        random.shuffle(id)
        return "".join(id)

    def CreateAccount(self):
        info = {
            "name" : input("Enter your name: "),
            "age"  : int(input("Enter your age: ")),
            "contact" : int(input("Enter your contact: ")),
            "email" : input("Enter your email ID: "),
            "pin" : int(input("Enter your Pin: ")),
            "accountNo." : Bank.__generate_accountno(),
            "balance" : 0
        } 
        if info["age"] < 18 or len(str(info["pin"])) != 4:
            print("Bank account cannot be created...")

        else:
            print("Bank Account Created Sucessfully...")
            for key , value in info.items():
                print(f"{key} : {value}")
            Bank.data.append(info)
            Bank.__update()


    def depositeMoney(self):
        accountNo = input("Enter your account number: ")
        pin = int(input("Enter your 4 digit pin: "))
        # user_data = [i for i in Bank.data if i["accountNo."] == accountNo and i["pin"]==pin]
        user_data = []
        for i in Bank.data:
            if i["accountNo."] == accountNo and i["pin"] == pin:
                user_data.append(i)
                break
        else:
            print("No such user exists...")
        


print("Press 1 for Creating account")
print("Press 2 for Depositing money")
print("Press 3 for withdrawing money")
user = Bank()

choice = int(input("Enter your choice: "))
if choice == 1:
    user.CreateAccount()
    print(user.data)
