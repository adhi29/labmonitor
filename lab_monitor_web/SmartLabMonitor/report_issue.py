import mysql.connector
from datetime import datetime

# Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Password1^2",  # 🔁 replace this
    database="smart_lab_monitor"
)
cursor = db.cursor(dictionary=True)

# Step 1: Fetch and list labs
cursor.execute("SELECT * FROM labs")
labs = cursor.fetchall()

print("\nAvailable Labs:")
for idx, lab in enumerate(labs, 1):
    print(f"{idx}. {lab['name']}")

lab_choice = int(input("Select a Lab: ")) - 1
lab_id = labs[lab_choice]["id"]
lab_name = labs[lab_choice]["name"]

# Step 2: Fetch computers from selected lab
cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab_id,))
computers = cursor.fetchall()

print("\nAvailable PCs:")
for idx, pc in enumerate(computers, 1):
    print(f"{idx}. {pc['pc_name']}")

pc_choice = int(input("Select your PC: ")) - 1
pc_id = computers[pc_choice]["id"]
pc_name = computers[pc_choice]["pc_name"]

# Step 3: Select issue type
issue_types = ["Software Missing", "Hardware Issue", "Network Problem", "Other"]
print("\nSelect Issue Type:")
for idx, issue in enumerate(issue_types, 1):
    print(f"{idx}. {issue}")

issue_type = issue_types[int(input("Your choice (1-4): ")) - 1]
description = input("Describe the issue: ")

# Step 4: Insert into issues table
cursor.execute("""
    INSERT INTO issues (lab_id, computer_id, issue_type, description, timestamp, status)
    VALUES (%s, %s, %s, %s, %s, 'Pending')
""", (lab_id, pc_id, issue_type, description, datetime.now()))

db.commit()
cursor.close()
db.close()

print("\n✅ Issue reported successfully.")
