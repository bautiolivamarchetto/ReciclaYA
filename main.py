import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Flask, render_template, request


app = Flask(__name__)
GOOGLE_PLACES_ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
GOOGLE_PLACES_FIELD_MASK = (
    "places.displayName,places.formattedAddress,places.location,"
    "places.editorialSummary"
)

WASTE_TYPES = {
    "plastico": "Plástico",
    "papel_carton": "Papel y cartón",
    "vidrio": "Vidrio",
    "metal": "Metal",
    "organicos": "Residuos orgánicos",
    "electronicos": "Aparatos electrónicos",
    "pilas": "Pilas y baterías",
    "textiles": "Textiles",
    "otros": "Otros",
}


class GooglePlacesError(Exception):
    pass


def search_google_places(city):
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if not api_key:
        raise GooglePlacesError(
            "Falta configurar la variable GOOGLE_MAPS_API_KEY para buscar lugares."
        )

    payload = {
        "textQuery": f"basureros y puntos de reciclaje en {city}",
        "pageSize": 20,
        "languageCode": "es",
    }
    api_request = Request(
        GOOGLE_PLACES_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": GOOGLE_PLACES_FIELD_MASK,
        },
        method="POST",
    )

    try:
        with urlopen(api_request, timeout=20) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 403:
            message = (
                "Google rechazó la clave. Verifica que Places API (New) esté "
                "habilitada y que la facturación y las restricciones sean correctas."
            )
        elif error.code == 429:
            message = "Se alcanzó el límite de consultas de Google Places. Inténtalo más tarde."
        else:
            message = f"Google Places respondió con el error {error.code}."
        raise GooglePlacesError(message) from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise GooglePlacesError(
            "No pudimos conectar con Google Places. Inténtalo de nuevo más tarde."
        ) from error

    if not isinstance(data, dict):
        raise GooglePlacesError("Google Places devolvió una respuesta inválida.")

    places_data = data.get("places", [])
    if not isinstance(places_data, list):
        raise GooglePlacesError("Google Places devolvió una lista de lugares inválida.")

    places = []
    for place in places_data:
        if not isinstance(place, dict):
            continue

        display_name = place.get("displayName", {})
        editorial_summary = place.get("editorialSummary", {})
        location = place.get("location", {})
        if not isinstance(display_name, dict):
            display_name = {}
        if not isinstance(editorial_summary, dict):
            editorial_summary = {}
        if not isinstance(location, dict):
            location = {}

        places.append(
            {
                "name": display_name.get("text") or "Lugar sin nombre",
                "address": place.get("formattedAddress") or "Dirección no disponible",
                "description": editorial_summary.get("text"),
                "latitude": location.get("latitude"),
                "longitude": location.get("longitude"),
            }
        )

    return places


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html", waste_types=WASTE_TYPES)

    name = request.form.get("name", "").strip()
    city = request.form.get("city", "").strip()
    wants_to_recycle = request.form.get("wants_to_recycle", "")
    selected_waste_types = request.form.getlist("waste_types")

    if (
        not name
        or not city
        or wants_to_recycle not in {"si", "no"}
        or not selected_waste_types
        or any(waste_type not in WASTE_TYPES for waste_type in selected_waste_types)
    ):
        return (
            render_template(
                "index.html",
                waste_types=WASTE_TYPES,
                error="Completa todos los campos y selecciona al menos un tipo de residuo.",
                form_data=request.form,
                selected_waste_types=selected_waste_types,
            ),
            400,
        )

    waste_labels = [WASTE_TYPES[waste_type] for waste_type in selected_waste_types]
    try:
        places = search_google_places(city)
        places_error = None
    except GooglePlacesError as error:
        app.logger.exception("No se pudieron cargar lugares desde Google Places.")
        places = []
        places_error = str(error)

    return (
        render_template(
            "form_result.html",
            name=name,
            city=city,
            wants_to_recycle=wants_to_recycle,
            waste_labels=waste_labels,
            places=places,
            places_error=places_error,
        ),
        503 if places_error else 200,
    )


if __name__ == "__main__":
    app.run(debug=True)
