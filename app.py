from flask import Flask, render_template, request, redirect, url_for, session
import os
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = "clave_super_secreta"

# Configuración de base de datos
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crew.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Carpeta para guardar imágenes de reconocimientos
UPLOAD_FOLDER = "static/reconocimientos"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Tabla de grados por cuerpo
grados = {
    "Policía Municipal": [
        "Recluta","Policía Raso","Policía Segundo","Policía Primero",
        "Suboficial","Oficial","Comandante"
    ],
    "Fiscalía General de la República": [
        "Auxiliar Investigador","Investigador","Agente del Ministerio Público",
        "Coordinador de Investigación","Subdirector","Director de Área","Fiscal Especializado"
    ],
    "Guardia Nacional": [
        "Soldado","Cabo","Sargento Segundo","Sargento Primero",
        "Subteniente","Teniente","Capitán"
    ]
}

# Diccionario de usuarios (se mantiene en código duro)
usuarios = {
    "2512001": {
        "password": "Zendejas.56","rol": "admin","cuerpo": "Guardia Nacional",
        "nombre": "Axel Zendejas","edad": 19,"tipo_sangre": "A+","estatura": "1.71 m",
        "peso": "101.700 kg","localidad": "Rodeo, Durango","foto": "/static/img/axel.jpeg",
        "puntos": 0
    },
    "2512005": {
        "password": "Rangel12", "rol": "user", "cuerpo": "Policía Municipal",
        "nombre": "Marely Rangel", "edad": 27, "tipo_sangre": "O+", "estatura": "1.62 m",
        "peso": "71 kg", "localidad": "Reinosa Tamaulipas, México", "foto": "/static/img/marely.jpeg",
        "puntos": 0
    },
    "2512004": {
        "password": "Erick12", "rol": "user", "cuerpo": "Fiscalía General de la República",
        "nombre": "Erick Rodriguez", "edad": 14, "tipo_sangre": "A+", "estatura": "1.70 m",
        "peso": "68 kg", "localidad": "Ciudad de México", "foto": "/static/img/erick.png",
        "puntos": 0
    },
    "2512002": {
        "password": "Elflako09","rol": "user","cuerpo": "Fiscalía General de la República",
        "nombre": "Luis Valdes","edad": 24,"tipo_sangre": "O+","estatura": "1.85 m",
        "peso": "60.520","localidad": "Tijuana, México","foto": "/static/img/luis.png",
        "puntos": 0
    },
    "2512003": {
        "password": "Elplaga15","rol": "admin","cuerpo": "Policía Municipal",
        "nombre": "Alex Valdes","edad": 23,"tipo_sangre": "A+","estatura": "1.78 m",
        "peso": "63.503 kg","localidad": "Tijuana, México","foto": "/static/img/alex.jpeg",
        "puntos": 0
    },
}

# Modelos de base de datos
class Noticia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200), nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.now)

class Proeza(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.String, nullable=False)
    descripcion = db.Column(db.String(200), nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.now)

class Reconocimiento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.String, nullable=False)
    imagen = db.Column(db.String(200), nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.now)

class Puntos(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.String, nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.now)

# Función para calcular grado según puntos y cuerpo
def calcular_grado(cuerpo, puntos):
    niveles = grados[cuerpo]
    indice = min(puntos // 100, len(niveles) - 1)
    return niveles[indice]

# Inyección global de helpers en Jinja
@app.context_processor
def inject_helpers():
    def badges():
        session.setdefault("seen_noticias", 0)
        session.setdefault("seen_reconocimientos", 0)
        session.setdefault("seen_perfil", 0)

        noticias_unseen = max(Noticia.query.count() - session.get("seen_noticias", 0), 0)
        recon_unseen = max(Reconocimiento.query.count() - session.get("seen_reconocimientos", 0), 0)

        perfil_unseen = 0
        if "usuario" in session:
            usuario_id = session["usuario"]
            total_personal = Proeza.query.filter_by(usuario_id=usuario_id).count() + \
                             Reconocimiento.query.filter_by(usuario_id=usuario_id).count()
            perfil_unseen = max(total_personal - session.get("seen_perfil", 0), 0)

        return {
            "noticias": noticias_unseen,
            "reconocimientos": recon_unseen,
            "perfil": perfil_unseen
        }

    return dict(calcular_grado=calcular_grado, badges=badges)

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form["usuario"]
        password = request.form["password"]

        if usuario in usuarios and usuarios[usuario]["password"] == password:
            session["rol"] = usuarios[usuario]["rol"]
            session["usuario"] = usuario
            return redirect(url_for("perfil", id=usuario))
        else:
            return "Usuario o contraseña incorrectos"

    return render_template("login.html")

@app.route("/perfil/<id>")
def perfil(id):
    if "usuario" not in session or id != session["usuario"]:
        return redirect(url_for("login"))

    datos = usuarios[id]
    datos["grado"] = calcular_grado(datos["cuerpo"], datos["puntos"])
    proezas = Proeza.query.filter_by(usuario_id=id).order_by(Proeza.fecha.desc()).all()
    reconocimientos = Reconocimiento.query.filter_by(usuario_id=id).order_by(Reconocimiento.fecha.desc()).all()
    session["seen_perfil"] = len(proezas) + len(reconocimientos)
    return render_template("perfil.html", datos=datos, proezas=proezas, reconocimientos=reconocimientos)

@app.route("/dashboard")
def dashboard():
    if "rol" in session and session["rol"] == "admin":
        feed_proezas = Proeza.query.order_by(Proeza.fecha.desc()).all()
        feed_reconocimientos = Reconocimiento.query.order_by(Reconocimiento.fecha.desc()).all()
        return render_template("dashboard.html", usuarios=usuarios, proezas=feed_proezas, reconocimientos=feed_reconocimientos)
    else:
        return redirect(url_for("login"))

@app.route("/subir_puntos", methods=["POST"])
def subir_puntos():
    if "rol" in session and session["rol"] == "admin":
        usuario = request.form["usuario"]
        puntos = int(request.form["puntos"])
        if usuario in usuarios:
            usuarios[usuario]["puntos"] += puntos
            registro = Puntos(usuario_id=usuario, cantidad=puntos)
            db.session.add(registro)
            db.session.commit()
        return redirect(url_for("perfil", id=usuario))
    else:
        return redirect(url_for("login"))

@app.route("/agregar_proeza", methods=["POST"])
def agregar_proeza():
    if "rol" in session and session["rol"] == "admin":
        usuario = request.form["usuario"]
        proeza = request.form["proeza"].strip()
        if usuario in usuarios and proeza:
            nueva = Proeza(usuario_id=usuario, descripcion=proeza)
            db.session.add(nueva)
            db.session.commit()
        return redirect(url_for("perfil", id=usuario))
    else:
        return redirect(url_for("login"))

@app.route("/agregar_reconocimiento", methods=["POST"])
def agregar_reconocimiento():
    if "rol" in session and session["rol"] == "admin":
        usuario = request.form["usuario"]
        imagen = request.files.get("imagen")

        if usuario in usuarios and imagen and imagen.filename:
            filename = secure_filename(imagen.filename)
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            imagen.save(save_path)
            ruta_publica = f"/static/reconocimientos/{filename}"

            nuevo = Reconocimiento(usuario_id=usuario, imagen=ruta_publica)
            db.session.add(nuevo)
            db.session.commit()

        return redirect(url_for("perfil", id=usuario))
    else:
        return redirect(url_for("login"))

@app.route("/noticias")
def noticias_view():
    todas = Noticia.query.order_by(Noticia.fecha.desc()).all()
    session["seen_noticias"] = len(todas)
    return render_template("noticias.html", noticias=todas)

@app.route("/agregar_noticia", methods=["POST"])
def agregar_noticia():
    if "rol" in session and session["rol"] == "admin":
        titulo = request.form.get("titulo","").strip()
        contenido = request.form.get("contenido","").strip()
        if titulo and contenido:
            nueva = Noticia(titulo=titulo, contenido=contenido)
            db.session.add(nueva)
            db.session.commit()
        return redirect(url_for("noticias_view"))
    else:
        return redirect(url_for("login"))

@app.route("/reconocimientos")
def reconocimientos_view():
    feed = Reconocimiento.query.order_by(Reconocimiento.fecha.desc()).all()
    session["seen_reconocimientos"] = len(feed)
    return render_template("reconocimientos.html", feed=feed)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("inicio"))

if __name__ == "__main__":
    # Crear las tablas dentro del contexto de la aplicación
    with app.app_context():
        db.create_all()  # crea las tablas si no existen
    app.run(debug=True)