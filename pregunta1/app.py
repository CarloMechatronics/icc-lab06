import os
from flask import Flask, render_template, request, flash
import requests

app = Flask(__name__)
app.secret_key = "dev-only-change-me"

POKEAPI_BASE = "https://pokeapi.co/api/v2/pokemon/"

def fetch_pokemon(name: str):
    """Consulta PokeAPI y forma el payload que usará la plantilla."""
    if not name:
        raise ValueError("Nombre vacío.")

    q = name.strip().lower()
    url = f"{POKEAPI_BASE}{q}"
    headers = {"User-Agent": "icc-lab06-p1/1.0"}
    r = requests.get(url, headers=headers, timeout=12)

    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()

    # Tipos
    types = [t["type"]["name"] for t in data.get("types", [])]

    # Movimientos (muchos); mostramos 12 y revelamos el total en un <details>
    moves_all = [m["move"]["name"] for m in data.get("moves", [])]
    moves_preview = moves_all[:12]

    # Sprites (4 solicitados)
    sp = data.get("sprites", {}) or {}
    images = {
        "front_default": sp.get("front_default"),
        "back_default": sp.get("back_default"),
        "front_shiny": sp.get("front_shiny"),
        "back_shiny": sp.get("back_shiny"),
    }

    return {
        "name": data.get("name", q),
        "types": types,
        "moves_preview": moves_preview,
        "moves_total": len(moves_all),
        "moves_all": moves_all,
        "images": images
    }

@app.route("/", methods=["GET", "POST"])
def index():
    ctx = {}
    if request.method == "POST":
        name = (request.form.get("pokemon_name") or "").strip()
        ctx["last_query"] = name
        if not name:
            flash("Ingresa el nombre de un Pokémon (ej. pikachu).")
        else:
            try:
                result = fetch_pokemon(name)
                if result is None:
                    flash(f"No encontré el Pokémon '{name}'.")
                else:
                    ctx["result"] = result
            except Exception as e:
                flash(f"Ocurrió un error al consultar la API: {e}")
    return render_template("index.html", **ctx)

if __name__ == "__main__":
    app.run(debug=True)
