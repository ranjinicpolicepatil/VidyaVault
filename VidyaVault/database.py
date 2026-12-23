import mysql.connector

try:
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Ranjini@2006",
        database="vidyavault"
    )

    if connection.is_connected():
        print("VidyaVault Database Connected Successfully!")

except mysql.connector.Error as error:
    print("Database Connection Failed:", error)
