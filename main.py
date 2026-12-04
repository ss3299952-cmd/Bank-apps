
import json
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
    def update(cls):
        with open("data.json" ,"w") as fs:
            fs.write(json.dumps(Bank.data))      
    def __generate_accountno():
        digits = random.choices(string.digits , k = 3)
        alpha = random.choices(string.ascii_letters, k = 2)
        special  = random.choices ("@#$%^&*()" , k = 2)
        id = digits + alpha + special
        random.shuffle(id)
        return "".join(id)


    def createAccount(self):
        info = {
            "name" : input("Enter your name:"),
            "age" : int(input("Enter your age")),
            "contact" : int(input("enter your contact no.")),
            "email" : input("enter your email ID"),
            "Pin" : int(input("enter your Pin")),
            "account no." : Bank.__generate_accountno(),
            "Balance" : 0
            
        }
        if info["age"] < 18 or len(str(info["Pin"])) != 4:
            print("Bank account cannot be created...")

        else:
            print("Bank Account Created sucessfully..")
            for key, value in info.items():
                print(f"{key} : {value}")
            Bank.data.append(info)
            Bank.update()
    
    def depositeMoney(self):
        accountno = (input("Enter your account no."))
        pin = int(input("Enter your 4 digit pin"))
        user = []
        for i in Bank.data:
            if i["account no."] == accountno and i["Pin"] == pin:
                user.append(i)
        if user == False:
            print("No such user found")
        else:
            amount = int(input("Enter amount to deposit :"))
            if amount > 10000 or amount <0:
                print("Sorry too big amount")
            else:
                user[0]["Balance"] += amount
                Bank.update()
                print("Money deposited successfully...")

    def withdrawmoney(self):
        accountno = (input("Enter your account no."))
        pin = int(input("Enter your 4 digit pin"))
        user = []
        for i in Bank.data:
            if i["account no."] == accountno and i["Pin"] == pin:
                user.append(i)
        if user == False:
            print("No such user found")
        else:
            amount = int(input("Enter amount to deposit :"))
            if user[0]["balance"] < amount:
                            print("Insufficent funds..")
            else:
                user[0]["balance"] += amount
                Bank.update()
                print("Money withdraw successfully...")

    def showDetails(self): 
        accountno = (input("Enter your account no."))
        pin = int(input("Enter your 4 digit pin"))
        user = []
        for i in Bank.data:
              if i["account no."] == accountNo and i["Pin"] == pin:
                   user.append(i)

        for key,value in user[0].items():
             print(f"{key} -> {value}")

    def updateDetails(self):
        accountno = (input("Enter your account no."))
        pin = int(input("Enter your 4 digit pin"))
        user = []
        for i in Bank.data:
             if i["account no."] == accountno and i["Pin"] == pin:
                user.append(i)

        if user == False:
            print("no such user exisis..")

        else:
            print("you cannot update account no. and your balance")

            print("Fill the details you want to update")

            new_info = {
                "name" : input("enter your name"),
                "pin" : input("enter your new pin"),
                "age" : input("enter your age"),
                "email" : input("enter your new email"),
                "contact" : input("enter your new contact number")
            }
            if new_info["name"] == "":
                new_info["name"] = user[0]["name"]

            if new_info["pin"] == "":
                new_info["pin"] = user[0]["pin"]

            if new_info["age"] == "":
                new_info["age"] = user[0]["age"]

            if new_info["email"] == "":
                new_info["email"] = user[0]["email"]

            if new_info["contact"] == "":
                new_info["contact"] = user[0]["contact"]

        new_info["account no."] = user[0]["account no."]
        new_info["Balance"] = user[0]["Balance"]

        if type(new_info["pin"]) == str:
            new_info["pin"] = int(new_info["pin"])

        if type(new_info["age"]) == str:
            new_info["age"] = int(new_info["age"])

        if type(new_info["contact"]) == str:
            new_info["contact"] = int(new_info["contact"])

        for i in new_info:
            if new_info[i] == user [0][i]:
                continue
            else:
                user[0][i] = new_info[i]

            Bank.update()
            print("Details updated succesfully")


    def deletedetails(self):
        accountno = (input("Enter your account no."))
        pin = int(input("Enter your 4 digit pin"))
        user = []
        for i in Bank.data:
             if i["account no."] == accountno and i["Pin"] == pin:
                user.append(i)

        if user == False:
             print("no such user exisis..")
        else:
            check = input("Do you reallu want to delete your account (Y/N):")
            if check == "N" or check == "n":
             print("bypassed")
            else:
                Bank.data.remove(user[0])
                Bank.update()
                print("datails removed successfully..")

    def minoraccount(self):
        
        info = {
        "Name(minor)": input("Enter the name of minor: "),
        "Name(major)": input("Enter the name of major(should be of mother or father): "),
        "age(minor)": int(input("Enter your age: ")),
        "age(major)": int(input("Enter the age of your joint member: ")),
        "contact": int(input("Enter your contact no.: ")),
        "email": input("Enter your email ID: "),
        "Pin": int(input("Enter your Pin: ")),
        "account no.": Bank.__generate_accountno(),
        "Balance": 0
    }
    
        if info["age(major)"] < 18 or len(str(info["Pin"])) != 4:
            print("Bank account cannot be created...")
        else:
            print("Bank Account Created successfully..")
        for key, value in info.items():
            print(f"{key} : {value}")
        Bank.data.append(info)
        Bank.update()


    def jointaccount(self):
        
        
        info = {
        "Name1": input("Enter the Name of first user: "),
        "Name2": input("Enter the Name of second user : "),
        "age1": int(input("Enter the age of first user: ")),
        "age2": int(input("Enter the age of second user :  ")),
        "contact": int(input("Enter your contact no.: ")),
        "email": input("Enter your email ID: "),
        "Pin": int(input("Enter your Pin: ")),
        "account no.": Bank.__generate_accountno(),
        "Balance": 0
    }
            
        if info["age1"] < 18 or len(str(info["Pin"])) != 4:
                    print("Bank account cannot be created...")
        else:
            print("Bank Account Created successfully..")
        for key, value in info.items():
            print(f"{key} : {value}")
        Bank.data.append(info)
        Bank.update()
         
                     






user = Bank()
while True:
    print("Press 1 for creating account")
    print("Press 2 for creating a minoraccount")
    print("Press 3 for creating a joint account")
    print("press 4 for depositing money")
    print("press 5 for withdraw money")
    print("Press 6 for show account details")
    print("Press 7 for updating details")
    print("Press 8 for delete detail")
    
    choice = int(input("Enter your choice"))
    if choice == 0:
        print("Bye...")
    break

if choice == 1:
        user.createAccount()
        
if choice == 2:
        user.minoraccount()

if choice == 3:
     user.jointaccount()

if choice == 4 :
    user.depositeMoney()
        
if choice == 5:
    user.withdrawmoney()

if choice == 6:
     user.showDetails()

if choice == 7:
    user.updateDetails()

if choice == 8:
     user.deletedetails()


