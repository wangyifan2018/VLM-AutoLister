"""Deterministic mock listing (used when VLM_BASE_URL is unset).

NOTE: This fixture always returns German-language e-commerce copy regardless of
``body.language`` or ``body.platform``. It is intentionally fixed so that CI
and local dev without a GPU produce predictable, reviewable output. If you need
locale-specific stubs, replace this function — do not use it as a production
language fallback.
"""

from __future__ import annotations

from schemas import ListingRequest, ListingResponse


def build_mock_listing(body: ListingRequest) -> ListingResponse:
    return ListingResponse(
        title=(
            "Aluminium-Schreibtisch-Ladestation 15W – "
            "kabellose Qi2/MagSafe-kompatible Schnellladung für iPhone & AirPods"
        ),
        bullet_points=[
            "15W Fast Wireless Charging: Qi2-optimiertes Coil-Layout mit thermischem Management für stabile Leistung ohne Drosselung bei Dauerlast.",
            "MagSafe-kompatibel & sicherer Stand: präzise Magnetausrichtung für iPhone 12–16-Serie; rutschfeste Silikonbasis schützt Tisch und Gerät.",
            "Premium-Aluminium-Unibody: CNC-gefräst, kühle Oberfläche, geringere Wärmeentwicklung als Kunststoff – längere Akku-Lebensdauer im Alltag.",
            "Dual-Zone-Design: gleichzeitiges Laden von Smartphone und Case-kompatiblen AirPods; LED-Status dezent dimmbar für Nachtmodus am Schreibtisch.",
            "Zertifizierte Sicherheit & Zukunftssicher: Überstrom-, Übertemperatur- und Fremdkörpererkennung; Firmware-Updates per App geplant (Roadmap).",
        ],
        description=(
            "Diese Schreibtisch-Lösung richtet sich an Power-User, die neben Kabelmanagement "
            "eine zuverlässige, schnelle induktive Ladung im Alltag erwarten. Der kompakte Fuß "
            "nimmt wenig Platz weg, die vertikale Ausrichtung hält Benachrichtigungen lesbar "
            "und spart Fläche neben Monitor und Tastatur. Im Lieferumfang: Ladestation, USB-C "
            "Kabel (1m), Schnellstartanleitung. Hinweis: Netzteil mindestens 20W USB-PD empfohlen "
            "für volle 15W am Telefon.\n\n"
            f"(Mock-Antwort; Anfrage: platform={body.platform!r}, language={body.language!r}, "
            f"tone={body.tone!r}.)"
        ),
        keywords=[
            "kabellose ladestation schreibtisch",
            "qi2 ladegerät 15w",
            "magsafe ladestation aluminium",
            "iphone schnellladen büro",
            "airpods wireless charger",
            "ladestation mit kühlung",
            "tisch organizer kabelmanagement",
        ],
    )
