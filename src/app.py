"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Character, Planet, FavoriteCharacter, FavoritePlanet
from sqlalchemy import select
# from models import Person

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace(
        "postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)

# Handle/serialize errors like a JSON object


@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

# generate sitemap with all your endpoints


@app.route('/')
def sitemap():
    return generate_sitemap(app)


@app.route('/user', methods=['GET'])
def get_users():
    print('prueba')
    all_users = User.query.all()
    print(all_users)
    results = list(map(lambda usuario: usuario.serialize(), all_users))
    print(results)

    response_body = {
        "msg": "estos son tus usuarios",
        "users": results
    }

    return jsonify(response_body), 200


@app.route('/character', methods=['GET'])
def get_characters():
    """ all_characters = Character.query.all() """
    all_characters = db.session.execute(select(Character)).scalars().all()
    results = list(
        map(lambda character: character.serialize(), all_characters))

    return jsonify(results), 200


@app.route('/character/<int:character_id>', methods=['GET'])
def get_character(character_id):
    # character = Character.query.filter_by(id = character_id).first()
    # character = db.session.execute(select(Character).where(Character.id == character_id)).scalar_one_or_none()
    character = db.session.get(Character, character_id)

    return jsonify(character.serialize()), 200


@app.route('/planet', methods=['GET'])
def get_planets():
    # all_planets = Planet.query.all()
    all_planets = db.session.execute(select(Planet)).scalars().all()
    results = list(map(lambda planet: planet.serialize(), all_planets))

    return jsonify(results), 200


@app.route('/planet/<int:planet_id>', methods=['GET'])
def get_planet(planet_id):
    # character = Character.query.filter_by(id = character_id).first()
    # character = db.session.execute(select(Character).where(Character.id == character_id)).scalar_one_or_none()
    planet = db.session.get(Planet, planet_id)

    return jsonify(planet.serialize()), 200

@app.route('/user/favorites', methods=['GET'])
def get_user_favorites():
    user_id = 2

    favorite_characters = FavoriteCharacter.query.filter_by(user_id=user_id).all()
    favorite_planets = FavoritePlanet.query.filter_by(user_id=user_id).all()

    characters = []
    for favorite in favorite_characters:
        character = db.session.get(Character, favorite.character_id)
        if character:
            characters.append(character.serialize())

    planets = []
    for favorite in favorite_planets:
        planet = db.session.get(Planet, favorite.planet_id)
        if planet:
            planets.append(planet.serialize())

    return jsonify({
        "user_id": user_id,
        "favorite_characters": characters,
        "favorite_planets": planets
    }), 200


@app.route('/character', methods=['POST'])
def post_characters():
    # all_characters = Character.query.all()
    body = request.json
    if "name"not in body:
        return "Debes enviar el nombre", 400
    if body["name"] == "":
        return jsonify({
            "msg": "El name no puede ser vacio",
        }) , 400
    character = Character(name=body['name'], gender=body['gender'], eye_color=body['eye_color'], height=body['height'], is_active=True)
    # character = Character(**body)
    db.session.add(character)
    db.session.commit()

    response_body = {
        "msg": "se creo el personajes",
        "characters": character.serialize()
    }

    return jsonify(response_body), 200

@app.route('/favorite/planet/<int:planet_id>', methods=['POST'])
def add_favorite_planet(planet_id):
    user_id = 2

    planet = db.session.get(Planet, planet_id)
    if planet is None:
        return jsonify({
            "msg": "planet no encontrado"
        }), 404

    # 🔥 comprobar duplicado
    existing = FavoritePlanet.query.filter_by(
        user_id=user_id,
        planet_id=planet_id
    ).first()

    if existing:
        return jsonify({
            "msg": "ya es favorito"
        }), 400

    new_favorite_planet = FavoritePlanet(
        user_id=user_id,
        planet_id=planet_id
    )

    db.session.add(new_favorite_planet)
    db.session.commit()

    return jsonify({
        "msg": "planeta favorito agregado",
        "favorite": new_favorite_planet.serialize()
    }), 200

@app.route('/favorite/people/<int:people_id>', methods=['POST'])
def add_favorite_character(people_id):
    user_id = 2

    character = db.session.get(Character, people_id)
    if character is None:
        return jsonify({
            "msg": "character no encontrado"
        }), 404

    # 🔥 comprobar duplicado
    existing = FavoriteCharacter.query.filter_by(
        user_id=user_id,
        character_id=people_id
    ).first()

    if existing:
        return jsonify({
            "msg": "ya es favorito"
        }), 400

    new_favorite_character = FavoriteCharacter(
        user_id=user_id,
        character_id=people_id
    )

    db.session.add(new_favorite_character)
    db.session.commit()

    return jsonify({
        "msg": "personaje favorito agregado",
        "favorite": new_favorite_character.serialize()
    }), 200

@app.route('/character/<int:character_id>', methods=['DELETE'])
def delete_character(character_id):
    # character = Character.query.filter_by(id = character_id).first()
    # character = db.session.execute(select(Character).where(Character.id == character_id)).scalar_one_or_none()
    character = db.session.get(Character, character_id)
    if character is None:
        return {
            "msg": "error eliminando el personaje",
            "msd_error": f"no se encontro el personaje{character_id}"
        }, 400 
    db.session.delete(character)
    db.session.commit()
    response_body = {
        "msg": "Se elimino el personaje",
        "character": character.serialize()
    }

    return jsonify(response_body), 200 

@app.route('/favorite/planet/<int:planet_id>', methods=['DELETE'])
def delete_favorite_planet(planet_id):
    user_id = 2

    favorite_planet = FavoritePlanet.query.filter_by(
        user_id=user_id,
        planet_id=planet_id
    ).first()

    if favorite_planet is None:
        return jsonify({
            "msg": "favorito no encontrado"
        }), 404

    db.session.delete(favorite_planet)
    db.session.commit()

    return jsonify({
        "msg": "planeta favorito eliminado"
    }), 200

@app.route('/favorite/people/<int:people_id>', methods=['DELETE'])
def delete_favorite_character(people_id):
    user_id = 2

    favorite_character = FavoriteCharacter.query.filter_by(
        user_id=user_id,
        character_id=people_id
    ).first()

    if favorite_character is None:
        return jsonify({
            "msg": "favorito no encontrado"
        }), 404

    db.session.delete(favorite_character)
    db.session.commit()

    return jsonify({
        "msg": "personaje favorito eliminado"
    }), 200







@app.route('/test', methods=['GET'])
def test():

    response_body = {
        "msg": "test"
    }

    return jsonify(response_body), 200


# this only runs if `$ python src/app.py` is executed
if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
