
import os
import uuid
import mysql.connector

from flask import Flask, render_template, request, redirect, flash, session, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get(
    "VIDYAVAULT_SECRET_KEY",
    "dev-only-change-this-key"
)

UPLOAD_FOLDER = os.path.join("static", "uploads")
TEXTBOOK_FOLDER = os.path.join("static", "textbooks")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TEXTBOOK_FOLDER, exist_ok=True)


def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password=os.environ.get("VIDYAVAULT_DB_PASSWORD", "Ranjini@2006"),
            database="vidyavault",
            connection_timeout=5
        )
    except mysql.connector.Error as e:
        print("DATABASE ERROR:", e)
        raise


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]
        language = request.form.get("language", "English")

        db = get_db_connection()
        cursor = db.cursor()

        try:
            cursor.execute(
                """INSERT INTO users
                (name, email, password_hash, role, preferred_language)
                VALUES (%s,%s,%s,%s,%s)""",
                (name, email, generate_password_hash(password), role, language)
            )
            db.commit()
            flash("Registration successful!")
            return redirect("/login")

        except mysql.connector.Error:
            db.rollback()
            flash("Registration failed. Check whether the email already exists.")

        finally:
            cursor.close()
            db.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        cursor.close()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "student":
                return redirect("/student_dashboard")

            return redirect("/teacher_dashboard")

        flash("Invalid login details.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/student_dashboard")
def student_dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "student":
        return redirect("/")

    return render_template("student_dashboard.html", name=session["name"])


@app.route("/teacher_dashboard")
def teacher_dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return redirect("/")

    return render_template("teacher_dashboard.html", name=session["name"])


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return "Teacher access only", 403

    if request.method == "POST":
        file = request.files.get("resource_file")

        if not file or not file.filename:
            flash("Select a file first.")
            return redirect("/upload")

        filename = str(uuid.uuid4()) + "_" + secure_filename(file.filename)
        file.save(os.path.join(UPLOAD_FOLDER, filename))

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            """INSERT INTO learning_resources
            (title, subject, class_level, curriculum,
             language, file_path, uploaded_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (
                request.form["title"],
                request.form["subject"],
                request.form["class_level"],
                request.form["curriculum"],
                request.form["language"],
                filename,
                session["user_id"]
            )
        )

        db.commit()
        cursor.close()
        db.close()

        flash("Resource uploaded successfully!")
        return redirect("/resources")

    return render_template("upload.html")


@app.route("/resources")
def resources():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM learning_resources ORDER BY resource_id DESC"
    )
    all_resources = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("resources.html", resources=all_resources)


# AI LEARNING ASSISTANT

# ==========================================
# VIDYAVAULT - FOUR CORE RESEARCH FEATURES
# ==========================================

@app.route('/ai-assistant', methods=['GET', 'POST'])
def ai_assistant():
    if 'user_id' not in session:
        return redirect('/login')

    answer = ""

    knowledge = {
        "photosynthesis": {
            "English": "Photosynthesis is the process by which green plants prepare food using sunlight, water and carbon dioxide. Oxygen is released.",
            "Kannada": "ದ್ಯುತಿಸಂಶ್ಲೇಷಣೆ ಎಂದರೆ ಹಸಿರು ಸಸ್ಯಗಳು ಸೂರ್ಯನ ಬೆಳಕು, ನೀರು ಮತ್ತು ಇಂಗಾಲದ ಡೈಆಕ್ಸೈಡ್ ಬಳಸಿ ಆಹಾರ ತಯಾರಿಸುವ ಪ್ರಕ್ರಿಯೆ."
        },
        "water cycle": {
            "English": "The water cycle is the continuous movement of water through evaporation, condensation and precipitation.",
            "Kannada": "ಜಲಚಕ್ರವು ಆವಿಯಾಗುವಿಕೆ, ಘನೀಕರಣ ಮತ್ತು ಮಳೆಯ ಮೂಲಕ ನೀರು ನಿರಂತರವಾಗಿ ಚಲಿಸುವ ಪ್ರಕ್ರಿಯೆಯಾಗಿದೆ."
        },
        "fractions": {
            "English": "A fraction represents a part of a whole. It contains a numerator and denominator.",
            "Kannada": "ಭಿನ್ನರಾಶಿ ಎಂದರೆ ಒಂದು ಪೂರ್ಣದ ಭಾಗ. ಇದರಲ್ಲಿ ಅಂಶ ಮತ್ತು ಛೇದ ಇರುತ್ತವೆ."
        },
        "force": {
            "English": "Force is a push or pull that can change an object's motion, speed or shape.",
            "Kannada": "ಬಲ ಎಂದರೆ ವಸ್ತುವಿನ ಚಲನೆ, ವೇಗ ಅಥವಾ ಆಕಾರವನ್ನು ಬದಲಾಯಿಸಬಲ್ಲ ತಳ್ಳುವಿಕೆ ಅಥವಾ ಎಳೆಯುವಿಕೆ."
        },
        "ecosystem": {
            "English": "An ecosystem is a community of living organisms interacting with their environment.",
            "Kannada": "ಪರಿಸರ ವ್ಯವಸ್ಥೆ ಎಂದರೆ ಜೀವಿಗಳು ತಮ್ಮ ಪರಿಸರದೊಂದಿಗೆ ಪರಸ್ಪರ ಸಂಬಂಧ ಹೊಂದಿರುವ ವ್ಯವಸ್ಥೆ."
        }
    }

    if request.method == 'POST':
        topic = request.form.get('topic', '').strip().lower()
        language = request.form.get('language', 'English')

        result = knowledge.get(topic)

        if result:
            answer = result.get(language, result['English'])
        else:
            answer = (
                "Topic not found in the prototype knowledge base. "
                "Try photosynthesis, water cycle, fractions, force or ecosystem."
            )

    return render_template('ai_assistant.html', answer=answer)


# ==========================================
# 2. BILINGUAL CONCEPT BRIDGE
# ==========================================

@app.route('/concept-bridge', methods=['GET', 'POST'])
def concept_bridge():
    if 'user_id' not in session:
        return redirect('/login')

    result = None

    concepts = {
        "photosynthesis": {
            "english": "Plants prepare food using sunlight, water and carbon dioxide.",
            "kannada": "ಸಸ್ಯಗಳು ಸೂರ್ಯನ ಬೆಳಕು, ನೀರು ಮತ್ತು ಇಂಗಾಲದ ಡೈಆಕ್ಸೈಡ್ ಬಳಸಿ ಆಹಾರ ತಯಾರಿಸುತ್ತವೆ.",
            "terms": [
                ("Sunlight", "ಸೂರ್ಯನ ಬೆಳಕು"),
                ("Water", "ನೀರು"),
                ("Carbon dioxide", "ಇಂಗಾಲದ ಡೈಆಕ್ಸೈಡ್"),
                ("Chlorophyll", "ಹರಿತ್ತು")
            ]
        },
        "force": {
            "english": "Force is a push or pull acting on an object.",
            "kannada": "ಬಲ ಎಂದರೆ ವಸ್ತುವಿನ ಮೇಲೆ ಕಾರ್ಯನಿರ್ವಹಿಸುವ ತಳ್ಳುವಿಕೆ ಅಥವಾ ಎಳೆಯುವಿಕೆ.",
            "terms": [
                ("Force", "ಬಲ"),
                ("Push", "ತಳ್ಳುವಿಕೆ"),
                ("Pull", "ಎಳೆಯುವಿಕೆ"),
                ("Motion", "ಚಲನೆ")
            ]
        },
        "water cycle": {
            "english": "Water continuously moves through evaporation, condensation and precipitation.",
            "kannada": "ಆವಿಯಾಗುವಿಕೆ, ಘನೀಕರಣ ಮತ್ತು ಮಳೆಯ ಮೂಲಕ ನೀರು ನಿರಂತರವಾಗಿ ಚಲಿಸುತ್ತದೆ.",
            "terms": [
                ("Evaporation", "ಆವಿಯಾಗುವಿಕೆ"),
                ("Condensation", "ಘನೀಕರಣ"),
                ("Precipitation", "ಮಳೆ")
            ]
        },
        "fraction": {
            "english": "A fraction represents a part of a whole.",
            "kannada": "ಭಿನ್ನರಾಶಿಯು ಒಂದು ಪೂರ್ಣದ ಭಾಗವನ್ನು ಸೂಚಿಸುತ್ತದೆ.",
            "terms": [
                ("Fraction", "ಭಿನ್ನರಾಶಿ"),
                ("Numerator", "ಅಂಶ"),
                ("Denominator", "ಛೇದ")
            ]
        }
    }

    if request.method == 'POST':
        topic = request.form.get('topic', '').strip().lower()
        result = concepts.get(topic)

    return render_template(
        'concept_bridge.html',
        result=result
    )


# ==========================================
# 3. KNOWLEDGE GAP DETECTOR
# ==========================================

@app.route('/knowledge-gap', methods=['GET', 'POST'])
def knowledge_gap():
    if 'user_id' not in session:
        return redirect('/login')

    questions = [
        {
            "question": "Which part of a plant absorbs water?",
            "options": ["Leaves", "Roots", "Flowers", "Stem"],
            "answer": "Roots",
            "concept": "Plant Structure"
        },
        {
            "question": "Which gas do plants absorb during photosynthesis?",
            "options": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"],
            "answer": "Carbon dioxide",
            "concept": "Photosynthesis"
        },
        {
            "question": "What is 1/2 + 1/2?",
            "options": ["1/4", "1", "2", "1/2"],
            "answer": "1",
            "concept": "Fractions"
        },
        {
            "question": "What is the SI unit of force?",
            "options": ["Joule", "Watt", "Newton", "Metre"],
            "answer": "Newton",
            "concept": "Force"
        },
        {
            "question": "What is water changing into vapour called?",
            "options": ["Condensation", "Evaporation", "Freezing", "Melting"],
            "answer": "Evaporation",
            "concept": "Water Cycle"
        }
    ]

    report = None

    if request.method == 'POST':
        correct = 0
        gaps = []

        for i, question in enumerate(questions):
            selected = request.form.get(f'q{i}')

            if selected == question['answer']:
                correct += 1
            else:
                gaps.append(question['concept'])

        report = {
            "score": correct,
            "total": len(questions),
            "percentage": round(correct / len(questions) * 100),
            "gaps": list(dict.fromkeys(gaps))
        }

    return render_template(
        'knowledge_gap.html',
        questions=questions,
        report=report
    )


# ==========================================
# 4. SMART LEARNING PATH
# ==========================================

@app.route('/learning-map')
def learning_map():
    if 'user_id' not in session:
        return redirect('/login')

    learning_paths = {
        "Mathematics": [
            {
                "topic": "Basic Numbers",
                "description": "Understand counting and number values."
            },
            {
                "topic": "Fractions",
                "description": "Understand parts of a whole."
            },
            {
                "topic": "Decimals",
                "description": "Learn decimal number representation."
            },
            {
                "topic": "Percentages",
                "description": "Understand values expressed out of 100."
            },
            {
                "topic": "Algebra",
                "description": "Learn variables and mathematical expressions."
            }
        ],
        "Science": [
            {
                "topic": "Basic Plants",
                "description": "Learn about plant parts."
            },
            {
                "topic": "Photosynthesis",
                "description": "Understand how plants prepare food."
            },
            {
                "topic": "Food Chain",
                "description": "Understand how energy moves between organisms."
            },
            {
                "topic": "Ecosystem",
                "description": "Understand relationships between organisms and their environment."
            }
        ]
    }

    return render_template(
        'learning_map.html',
        learning_paths=learning_paths
    )


# ==========================================
# OFFICIAL TEXTBOOK LIBRARY
# ==========================================

@app.route('/textbook-library')
def textbook_library():
    if 'user_id' not in session:
        return redirect('/login')

    sources = [
        {
            "curriculum": "NCERT",
            "classes": "Classes 1–10",
            "url": "https://ncert.nic.in/textbook.php"
        },
        {
            "curriculum": "Karnataka State Board",
            "classes": "Classes 1–10",
            "url": "https://textbooks.karnataka.gov.in/textbooks/en"
        }
    ]

    return render_template(
        'textbook_library.html',
        sources=sources
    )

if __name__ == "__main__":
    app.run(debug=True)
