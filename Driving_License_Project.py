# Driving License Checker

# User se age input lo.y
# - Agar age 18 ya zyada hai:
#   - User se test result input lo (pass ya fail).
#   - Agar result "pass" hai → License Approved
#   - Warna → Test Failedt.py
# - Agar age 18 se kam hai → Not Eligible

age = int(input("Enter your age: " ))
if age >= 18:
    word = input("Enter a test result(Pass/Fail): ")
    if word == 'Pass':
        print("License Approved")
    else:
        print("Test Failed")
else:
    print("Not Eligible")