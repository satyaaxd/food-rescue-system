
from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import math

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///foodrescue.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'Donor' or 'NGO'
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    capacity = db.Column(db.Integer, default=0) # Only for NGOs

class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    food_type = db.Column(db.String(100))
    quantity = db.Column(db.Integer)
    expiry_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='Available') # Available, Claimed, Delivered
    claimed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

# Haversine Formula for Distance Calculation
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/donate', methods=['POST'])
def donate():
    data = request.json
    expiry = datetime.now() + timedelta(minutes=int(data['expiry_mins']))
    new_donation = Donation(
        donor_id=data['donor_id'],
        food_type=data['food_type'],
        quantity=data['quantity'],
        expiry_time=expiry
    )
    db.session.add(new_donation)
    db.session.commit()
    return jsonify({"message": "Donation recorded", "id": new_donation.id})

@app.route('/api/matches/<int:donation_id>', methods=['GET'])
def get_matches(donation_id):
    donation = Donation.query.get(donation_id)
    donor = User.query.get(donation.donor_id)
    ngos = User.query.filter_by(role='NGO').all()
    
    matches = []
    now = datetime.now()
    time_left = (donation.expiry_time - now).total_seconds() / 60
    
    for ngo in ngos:
        dist = haversine(donor.lat, donor.lng, ngo.lat, ngo.lng)
        # Weighted Scoring Algorithm
        # Score = (Dist * 0.6) + (1/Time * 0.4) - lower is better
        score = (dist * 0.6) + ((1 / max(time_left, 1)) * 100 * 0.4)
        
        matches.append({
            "ngo_id": ngo.id,
            "name": ngo.name,
            "dist": round(dist, 2),
            "score": round(score, 2),
            "lat": ngo.lat,
            "lng": ngo.lng
        })
    
    # Sort by score ascending
    matches.sort(key=lambda x: x['score'])
    return jsonify(matches)

@app.route('/api/claim', methods=['POST'])
def claim():
    data = request.json
    donation = Donation.query.with_for_update().get(data['donation_id'])
    
    if donation.status != 'Available':
        return jsonify({"error": "Already claimed"}), 400
        
    donation.status = 'Claimed'
    donation.claimed_by = data['ngo_id']
    db.session.commit()
    return jsonify({"message": "Successfully claimed"})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Seed some data if empty
        if not User.query.first():
            db.session.add(User(name="Grand Hotel", role="Donor", lat=13.0827, lng=80.2707))
            db.session.add(User(name="City NGO A", role="NGO", lat=13.0475, lng=80.2089, capacity=100))
            db.session.add(User(name="Suburban NGO B", role="NGO", lat=13.1236, lng=80.1500, capacity=50))
            db.session.commit()
    app.run(debug=True)
