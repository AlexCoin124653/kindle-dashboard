import math
import os
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 600, 800
TZ = ZoneInfo("Europe/Paris")

# Courdimanche, France
LAT, LON = 49.038, 1.995


def load_font(size, bold=False):
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def weather_label(code):
    mapping = {
        0: "Clair",
        1: "Peu nuageux",
        2: "Nuageux",
        3: "Couvert",
        45: "Brouillard",
        48: "Givre",
        51: "Bruine",
        53: "Bruine",
        55: "Bruine forte",
        61: "Pluie faible",
        63: "Pluie",
        65: "Pluie forte",
        71: "Neige",
        73: "Neige",
        75: "Neige forte",
        80: "Averses",
        81: "Averses",
        82: "Averses fortes",
        95: "Orage",
    }
    return mapping.get(code, f"Code {code}")


def draw_weather_icon(draw, x, y, size, code):
    if code in (0, 1):
        r = size // 3
        cx, cy = x + size // 2, y + size // 2
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
        for i in range(8):
            ang = i * math.pi / 4
            x1 = cx + math.cos(ang) * (r + 4)
            y1 = cy + math.sin(ang) * (r + 4)
            x2 = cx + math.cos(ang) * (r + 11)
            y2 = cy + math.sin(ang) * (r + 11)
            draw.line([x1, y1, x2, y2], fill=0, width=3)
        return

    draw.ellipse([x + 6, y + size // 2 - 4, x + size - 14, y + size - 4], fill=255, outline=0, width=3)
    draw.ellipse([x + size // 3, y + 8, x + size - 6, y + size - 10], fill=255, outline=0, width=3)
    draw.rectangle([x + 14, y + size // 2 + 2, x + size - 10, y + size - 4], fill=255)
    draw.line([x + 14, y + size - 4, x + size - 10, y + size - 4], fill=0, width=3)

    if code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        for rx in (x + 14, x + 26, x + 38):
            if rx < x + size - 4:
                draw.line([rx, y + size + 2, rx - 4, y + size + 12], fill=0, width=2)

    if code >= 95:
        bx = x + size // 2
        by = y + size
        draw.polygon([(bx + 4, by), (bx - 6, by + 10), (bx + 2, by + 10), (bx - 4, by + 20)], fill=0)

    if code in (45, 48):
        for ry in (y + size + 3, y + size + 9):
            draw.line([x + 6, ry, x + size - 6, ry], fill=0, width=2)


def fetch_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m"
        "&hourly=temperature_2m,precipitation_probability,weather_code"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&timezone=Europe%2FParis&forecast_days=4"
    )
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    return r.json()


def main():
    now = datetime.now(TZ)
    data = fetch_weather()
    cur = data["current"]
    hourly = data["hourly"]
    daily = data["daily"]

    img = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(img)

    f_small = load_font(18)
    f_med = load_font(22, bold=True)
    f_title = load_font(26, bold=True)
    f_temp = load_font(92, bold=True)

    # Bandeau haut sans bordure externe
    draw.rectangle([0, 0, WIDTH, 56], fill=0)
    draw.text((20, 15), "COURDIMANCHE", fill=255, font=f_med)
    draw.text((335, 17), now.strftime("%d/%m  %H:%M"), fill=255, font=f_small)

    # Météo actuelle
    temp = round(cur["temperature_2m"])
    feels = round(cur["apparent_temperature"])
    hum = round(cur["relative_humidity_2m"])
    wind = round(cur["wind_speed_10m"])
    code = cur["weather_code"]
    cond = weather_label(code)

    draw.text((22, 82), f"{temp}°", fill=0, font=f_temp)
    draw_weather_icon(draw, 480, 86, 86, code)
    draw.text((210, 96), cond, fill=0, font=f_title)
    draw.text((210, 140), f"Ressenti {feels}°  |  Hum {hum}%", fill=60, font=f_small)
    draw.text((210, 174), f"Vent {wind} km/h", fill=60, font=f_small)

    draw.line([16, 232, WIDTH - 16, 232], fill=0, width=3)

    # Prochaines heures
    draw.text((20, 250), "PROCHAINES HEURES", fill=0, font=f_med)
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    probs = hourly["precipitation_probability"]
    hcodes = hourly["weather_code"]

    now_iso = now.strftime("%Y-%m-%dT%H:00")
    start_idx = 0
    for i, t in enumerate(times):
        if t >= now_iso:
            start_idx = i
            break

    col_w = (WIDTH - 40) // 6
    for idx in range(6):
        i = start_idx + idx * 2
        if i >= len(times):
            break
        x = 20 + idx * col_w
        draw.text((x + 6, 290), times[i][11:16], fill=70, font=f_small)
        draw_weather_icon(draw, x + 8, 316, 36, hcodes[i])
        draw.text((x + 12, 362), f"{round(temps[i])}°", fill=0, font=f_med)
        draw.text((x + 14, 392), f"{probs[i]}%", fill=90, font=f_small)

    draw.line([16, 430, WIDTH - 16, 430], fill=0, width=3)

    # Prévisions 3 jours
    draw.text((20, 448), "PROCHAINS JOURS", fill=0, font=f_med)
    y = 492
    for d in range(1, 4):
        dt = datetime.fromisoformat(daily["time"][d])
        tmin = round(daily["temperature_2m_min"][d])
        tmax = round(daily["temperature_2m_max"][d])
        pop = daily["precipitation_probability_max"][d]
        dcode = daily["weather_code"][d]
        lbl = weather_label(dcode)

        draw.rectangle([20, y, WIDTH - 20, y + 86], outline=0, width=2)
        draw_weather_icon(draw, 32, y + 14, 46, dcode)
        draw.text((96, y + 12), f"{dt.strftime('%a %d/%m').capitalize()}  —  {lbl}", fill=0, font=f_med)
        draw.text((96, y + 48), f"Min {tmin}°  /  Max {tmax}°  —  Pluie max {pop}%", fill=60, font=f_small)
        y += 98

    os.makedirs("docs", exist_ok=True)
    img.save(os.path.join("docs", "dashboard.png"), format="PNG", optimize=True)


if __name__ == "__main__":
    main()
