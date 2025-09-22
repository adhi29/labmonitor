import mysql.connector

# MySQL connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Password1^2",
    database="smart_lab_monitor"
)
cursor = db.cursor(dictionary=True)

# Subject-to-required software mapping
subject_requirements = {
    "Python Practical": ["python3"],
    "MySQL": ["mysql", "xampp"],
    "DAV": ["tableau", "powerbi"],
    "MAD": ["android studio"],
    "Cloud Computing": ["awscli"],
    "Deep Learning": ["tensorflow", "cuda"],
    "DWDM": ["cisco packet tracer"],
    "MongoDB": ["mongodb"],
    "MySQL Internal": ["mysql", "xampp"]
}

software_links = {
    "python3": "https://www.python.org/downloads/",
    "mysql": "https://dev.mysql.com/downloads/installer/",
    "xampp": "https://www.apachefriends.org/index.html",
    "tableau": "https://www.tableau.com/products/desktop/download",
    "powerbi": "https://powerbi.microsoft.com/en-us/downloads/",
    "android studio": "https://developer.android.com/studio",
    "awscli": "https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html",
    "tensorflow": "https://www.tensorflow.org/install",
    "cuda": "https://developer.nvidia.com/cuda-downloads",
    "hadoop": "https://hadoop.apache.org/releases.html",
    "mongodb": "https://www.mongodb.com/try/download/community",
    "cisco packet tracer": "https://www.netacad.com/courses/packet-tracer"
}

# 💡 Loop until user chooses to exit
while True:
    # Step 1: List labs
    cursor.execute("SELECT * FROM labs")
    labs = cursor.fetchall()

    print("\nAvailable Labs:")
    for idx, lab in enumerate(labs, 1):
        print(f"{idx}. {lab['name']}")

    # Validate lab selection
    while True:
        try:
            lab_choice = int(input("\nSelect a Lab (enter the number): ")) - 1
            if 0 <= lab_choice < len(labs):
                break
            else:
                print("❌ Invalid number. Please enter a valid lab number.")
        except ValueError:
            print("❌ Invalid input. Please enter a number.")

    selected_lab = labs[lab_choice]
    lab_id = selected_lab["id"]
    lab_name = selected_lab["name"]
    subject_name = selected_lab["subject"]

    required_software = subject_requirements.get(subject_name, [])

    print(f"\nSelected Lab: {lab_name}")
    print(f"Subject/Class: {subject_name}")

    # Step 2: Get PCs in selected lab
    cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab_id,))
    pcs = cursor.fetchall()

    # Step 3: Check software status
    print(f"\nTotal PCs in Lab: {len(pcs)}")
    print("\nSystem Readiness Report:")

    for pc in pcs:
        pc_id = pc["id"]
        pc_name = pc["pc_name"]

        cursor.execute("SELECT software_name FROM software_status WHERE computer_id = %s AND is_installed = TRUE", (pc_id,))
        installed = [row["software_name"] for row in cursor.fetchall()]
        missing = [sw for sw in required_software if sw not in installed]

        if not missing:
            print(f"✅ {pc_name} is READY")
        else:
            missing_with_links = [f"{sw} ({software_links.get(sw, 'No link')})" for sw in missing]
            print(f"❌ {pc_name} is MISSING: {', '.join(missing_with_links)}")

    # Ask if user wants to check another lab
    again = input("\nDo you want to check another lab? (yes/no): ").strip().lower()
    if again != "yes":
        print("👋 Exiting the application.")
        break

# Close DB connection
cursor.close()
db.close()
