from flask import Flask, request, jsonify, render_template_string
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Métriques Prometheus
REQUEST_COUNT = Counter('app_request_count', 'Nombre total de requetes', ['endpoint'])
STUDENT_COUNT = Gauge('app_student_count', 'Nombre actuel d etudiants')

# Configuration Gmail
GMAIL_USER = 'doloressong72@gmail.com'
GMAIL_PASSWORD = 'pqvzyoanwmyxfojh'

# Modèle de base de données
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    classe = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {"id": self.id, "nom": self.nom, "prenom": self.prenom, "classe": self.classe}

with app.app_context():
    db.create_all()
    STUDENT_COUNT.set(Student.query.count())

def send_email(subject, body):
    try:
        msg = MIMEMultipart()
        msg['From'] = GMAIL_USER
        msg['To'] = GMAIL_USER
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(GMAIL_USER, GMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Erreur email: {e}")
        return False

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>INPTIC - Gestion des Etudiants</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial, sans-serif; background: #f4f6f8; }
        .header { background: #2c3e50; color: white; padding: 20px 40px; }
        .header h1 { font-size: 24px; }
        .container { max-width: 900px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; border-radius: 10px; padding: 25px; margin-bottom: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .card h2 { color: #2c3e50; margin-bottom: 20px; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
        .form-row { display: flex; gap: 15px; margin-bottom: 15px; }
        .form-group { flex: 1; }
        .form-group label { display: block; margin-bottom: 5px; color: #555; font-weight: bold; }
        .form-group input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 14px; }
        .btn-add { background: #27ae60; color: white; padding: 10px 25px; border: none; border-radius: 5px; cursor: pointer; font-size: 15px; }
        .btn-add:hover { background: #219a52; }
        .btn-delete { background: #e74c3c; color: white; padding: 6px 15px; border: none; border-radius: 4px; cursor: pointer; }
        .btn-delete:hover { background: #c0392b; }
        table { width: 100%; border-collapse: collapse; }
        th { background: #2c3e50; color: white; padding: 12px; text-align: left; }
        td { padding: 10px 12px; border-bottom: 1px solid #eee; }
        tr:hover { background: #f9f9f9; }
        .badge { background: #3498db; color: white; padding: 3px 10px; border-radius: 12px; font-size: 13px; }
        .alert { padding: 10px 15px; border-radius: 5px; margin-bottom: 15px; }
        .alert-success { background: #d4edda; color: #155724; }
        .alert-error { background: #f8d7da; color: #721c24; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎓 INPTIC - Gestion des Etudiants</h1>
    </div>
    <div class="container">
        <div class="card">
            <h2>➕ Ajouter un Etudiant</h2>
            <div id="alert"></div>
            <div class="form-row">
                <div class="form-group">
                    <label>Nom</label>
                    <input type="text" id="nom" placeholder="Entrez le nom" />
                </div>
                <div class="form-group">
                    <label>Prénom</label>
                    <input type="text" id="prenom" placeholder="Entrez le prénom" />
                </div>
                <div class="form-group">
                    <label>Classe</label>
                    <input type="text" id="classe" placeholder="Ex: LP-DAR" />
                </div>
            </div>
            <button class="btn-add" onclick="addStudent()">➕ Ajouter</button>
        </div>

        <div class="card">
            <h2>📋 Liste des Etudiants <span class="badge" id="count">0</span></h2>
            <table>
                <thead>
                    <tr><th>ID</th><th>Nom</th><th>Prénom</th><th>Classe</th><th>Action</th></tr>
                </thead>
                <tbody id="studentList"></tbody>
            </table>
        </div>
    </div>

    <script>
        function showAlert(msg, type) {
            document.getElementById('alert').innerHTML = '<div class="alert alert-' + type + '">' + msg + '</div>';
            setTimeout(() => document.getElementById('alert').innerHTML = '', 3000);
        }

        function loadStudents() {
            fetch('/students')
                .then(r => r.json())
                .then(data => {
                    const tbody = document.getElementById('studentList');
                    document.getElementById('count').textContent = data.students.length;
                    tbody.innerHTML = '';
                    data.students.forEach(s => {
                        tbody.innerHTML += '<tr><td>' + s.id + '</td><td>' + s.nom + '</td><td>' + s.prenom + '</td><td>' + s.classe + '</td><td><button class="btn-delete" onclick="deleteStudent(' + s.id + ')">🗑️ Supprimer</button></td></tr>';
                    });
                });
        }

        function addStudent() {
            const nom = document.getElementById('nom').value.trim();
            const prenom = document.getElementById('prenom').value.trim();
            const classe = document.getElementById('classe').value.trim();
            if (!nom || !prenom || !classe) { showAlert('Veuillez remplir tous les champs !', 'error'); return; }
            fetch('/students', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nom, prenom, classe})
            })
            .then(r => r.json())
            .then(data => {
                showAlert('Etudiant ajouté avec succès !', 'success');
                document.getElementById('nom').value = '';
                document.getElementById('prenom').value = '';
                document.getElementById('classe').value = '';
                loadStudents();
            });
        }

        function deleteStudent(id) {
            fetch('/students/' + id, {method: 'DELETE'})
            .then(r => r.json())
            .then(data => {
                showAlert('Etudiant supprimé !', 'success');
                loadStudents();
            });
        }

        loadStudents();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    REQUEST_COUNT.labels(endpoint='/').inc()
    return render_template_string(HTML_TEMPLATE)

@app.route('/students', methods=['GET'])
def get_students():
    REQUEST_COUNT.labels(endpoint='/students').inc()
    students = Student.query.all()
    return jsonify({"students": [s.to_dict() for s in students]})

@app.route('/students', methods=['POST'])
def add_student():
    data = request.get_json()
    student = Student(nom=data['nom'], prenom=data['prenom'], classe=data['classe'])
    db.session.add(student)
    db.session.commit()
    STUDENT_COUNT.set(Student.query.count())
    REQUEST_COUNT.labels(endpoint='/students').inc()
    send_email(
        f"Nouvel etudiant ajouté - {data['nom']} {data['prenom']}",
        f"Un nouvel etudiant a été ajouté :\n\nNom: {data['nom']}\nPrénom: {data['prenom']}\nClasse: {data['classe']}"
    )
    return jsonify({"message": "Etudiant ajouté", "student": student.to_dict()})

@app.route('/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Etudiant non trouvé"}), 404
    db.session.delete(student)
    db.session.commit()
    STUDENT_COUNT.set(Student.query.count())
    send_email(
        f"Etudiant supprimé - {student.nom} {student.prenom}",
        f"Un etudiant a été supprimé :\n\nNom: {student.nom}\nPrénom: {student.prenom}\nClasse: {student.classe}"
    )
    return jsonify({"message": "Etudiant supprimé"})

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
