from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)

# Veritabanı Yapılandırması
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Modeller
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)

class SensorLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    toprak_nem = db.Column(db.Float, nullable=False)
    hava_sicaklik = db.Column(db.Float, nullable=False)
    hava_nem = db.Column(db.Float, nullable=False)
    risk_skoru = db.Column(db.Integer)
    tavsiye = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter_by(username=data['username']).first():
        return jsonify({"status": "error", "message": "Kullanıcı adı zaten var!"}), 400
    new_user = User(username=data['username'], password=data['password'])
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"status": "success"}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(username=data['username'], password=data['password']).first()
    if user: return jsonify({"status": "success", "username": user.username})
    return jsonify({"status": "error", "message": "Hatalı bilgiler!"}), 401

@app.route('/api/sensor-data', methods=['POST'])
def receive_data():
    data = request.json
    tn = data['toprak_nem']
    hs = data['hava_sicaklik']
    hn = data['hava_nem']
    
    # Karar Algoritması
    risk = int(100 - tn)
    if tn < 30:
        advice = "KRİTİK: Toprak çok kuru, ACİL SULAMA başlatıldı!"
    elif tn > 70:
        advice = "DOYGUNLUK: Nem oranı çok yüksek, sulamayı DURDURUN."
    else:
        advice = "STABİL: Nem oranı ideal, sistem beklemede."
        
    new_log = SensorLog(toprak_nem=tn, hava_sicaklik=hs, hava_nem=hn, risk_skoru=risk, tavsiye=advice)
    db.session.add(new_log)
    db.session.commit()
    return jsonify({"status": "success"}), 201

@app.route('/api/get-logs', methods=['GET'])
def get_logs():
    logs = SensorLog.query.order_by(SensorLog.id.desc()).limit(10).all()
    return jsonify([{"nem": l.toprak_nem, "sicaklik": l.hava_sicaklik, "h_nem": l.hava_nem, "risk": l.risk_skoru, "advice": l.tavsiye} for l in logs])

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)