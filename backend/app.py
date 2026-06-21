from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///food_delivery.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
CORS(app)

db = SQLAlchemy(app)

# Models
class Restaurant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    food_items = db.relationship('FoodItem', backref='restaurant', lazy=True)

class NGO(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    orders = db.relationship('Order', backref='ngo', lazy=True)

class FoodItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price_per_kg = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngo.id'), nullable=False)
    food_item_id = db.Column(db.Integer, db.ForeignKey('food_item.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    food_item = db.relationship('FoodItem', backref='orders')

# Restaurant APIs
@app.route('/api/restaurants', methods=['POST'])
def create_restaurant():
    data = request.json
    restaurant = Restaurant(name=data['name'], contact=data['contact'], location=data['location'])
    db.session.add(restaurant)
    db.session.commit()
    return jsonify({'id': restaurant.id, 'message': 'Restaurant created'}), 201

@app.route('/api/restaurants', methods=['GET'])
def get_restaurants():
    restaurants = Restaurant.query.all()
    return jsonify([{'id': r.id, 'name': r.name, 'contact': r.contact, 'location': r.location} for r in restaurants])

@app.route('/api/restaurants/<int:id>/food-items', methods=['POST'])
def add_food_item(restaurant_id):
    data = request.json
    food_item = FoodItem(
        restaurant_id=restaurant_id, name=data['name'], quantity=data['quantity'],
        price_per_kg=data['price_per_kg'], description=data.get('description', ''),
        expires_at=datetime.fromisoformat(data['expires_at'])
    )
    db.session.add(food_item)
    db.session.commit()
    return jsonify({'id': food_item.id, 'message': 'Food item added'}), 201

@app.route('/api/restaurants/<int:id>/food-items', methods=['GET'])
def get_restaurant_food_items(restaurant_id):
    food_items = FoodItem.query.filter_by(restaurant_id=restaurant_id, is_available=True).all()
    return jsonify([{'id': f.id, 'name': f.name, 'quantity': f.quantity, 'price_per_kg': f.price_per_kg,
                    'description': f.description, 'expires_at': f.expires_at.isoformat()} for f in food_items])

# NGO APIs
@app.route('/api/ngos', methods=['POST'])
def create_ngo():
    data = request.json
    ngo = NGO(name=data['name'], contact=data['contact'], location=data['location'])
    db.session.add(ngo)
    db.session.commit()
    return jsonify({'id': ngo.id, 'message': 'NGO created'}), 201

@app.route('/api/ngos', methods=['GET'])
def get_ngos():
    ngos = NGO.query.all()
    return jsonify([{'id': n.id, 'name': n.name, 'contact': n.contact, 'location': n.location} for n in ngos])

@app.route('/api/ngos/<int:id>/orders', methods=['POST'])
def create_order(ngo_id):
    data = request.json
    food_item = FoodItem.query.get(data['food_item_id'])
    if not food_item or not food_item.is_available:
        return jsonify({'error': 'Food item not available'}), 404
    if food_item.quantity < data['quantity']:
        return jsonify({'error': 'Insufficient quantity'}), 400
    total_price = data['quantity'] * food_item.price_per_kg
    order = Order(ngo_id=ngo_id, food_item_id=data['food_item_id'], quantity=data['quantity'],
                  total_price=total_price, status='pending')
    food_item.quantity -= data['quantity']
    if food_item.quantity == 0:
        food_item.is_available = False
    db.session.add(order)
    db.session.commit()
    return jsonify({'id': order.id, 'total_price': total_price, 'message': 'Order created'}), 201

@app.route('/api/ngos/<int:id>/orders', methods=['GET'])
def get_ngo_orders(ngo_id):
    orders = Order.query.filter_by(ngo_id=ngo_id).all()
    return jsonify([{'id': o.id, 'food_name': o.food_item.name, 'quantity': o.quantity,
                    'total_price': o.total_price, 'status': o.status} for o in orders])

# Public APIs
@app.route('/api/food-items/available', methods=['GET'])
def get_available_food_items():
    food_items = FoodItem.query.filter_by(is_available=True).all()
    return jsonify([{'id': f.id, 'restaurant_id': f.restaurant_id, 'restaurant_name': f.restaurant.name,
                    'restaurant_location': f.restaurant.location, 'name': f.name, 'quantity': f.quantity,
                    'price_per_kg': f.price_per_kg, 'description': f.description,
                    'expires_at': f.expires_at.isoformat()} for f in food_items])

@app.route('/api/orders/<int:id>/confirm', methods=['POST'])
def confirm_order(order_id):
    order = Order.query.get(order_id)
    if order:
        order.status = 'confirmed'
        db.session.commit()
        return jsonify({'message': 'Order confirmed'})
    return jsonify({'error': 'Order not found'}), 404

@app.route('/api/orders/<int:id>/deliver', methods=['POST'])
def deliver_order(order_id):
    order = Order.query.get(order_id)
    if order:
        order.status = 'delivered'
        db.session.commit()
        return jsonify({'message': 'Order delivered'})
    return jsonify({'error': 'Order not found'}), 404

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
