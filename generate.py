import datetime
import os
import urllib.parse
import urllib.request
import json
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 600, 800
LAT, LON = 49.042, 2.008  # Courdimanche, France
CITY_LABEL = "COURDIMANCHE"
OUTPUT_PATH = os.path.join("docs", "dashboard.png")

WMO_LABELS_FR = {
    0: "Ciel clair",
    1: "Peu nuageux",
    2: "Partiellement nuageux",
    3: "Couvert",
    45: "Brouillard",
    48: "Brouillard givrant",
    51: "Bruine légère",
    53: "Bruine modérée",
    55: "Bruine dense",
    56: "Bruine verglaçante",
    57: "Bruine verglaçante forte",
    61: "Pluie faible",
    63: "Pluie modérée",
    65: "Pluie forte",
    66: "Pluie verglaçante",
    67: "Pluie verglaçante forte",
    71: "Neige faible",
    73: "Neige modérée",
    75: "Neige forte",
    77: "Grains de neige",
    80: "Averses faibles",
    81: "Averses modérées",
    82: "Averses fortes",
    85: "Averses de neige",
    86: "Averses de neige fortes",
    95: "Orage",
    96: "Orage et grêle",
    99: "Orage et grêle forte",
}

DAYS_FR = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def fetch_weather() -> dict:
    params = {
        "latitude": LAT,
        "longitude": LON,
        "timezone": "Europe/Paris",
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
        "hourly": "temperature_2m,precipitation_probability,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 4,
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-dashboard/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def icon_kind(code: int) -> str:
    if code == 0:
        return "sun"
    if code in (1, 2):
        return "partly"
    if code in (3, 45, 48):
        return "cloud"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (95, 96, 99):
        return "storm"
    return "rain"


def draw_weather_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, code: int) -> None:
    kind = icon_kind(code)
    r = size // 4

    if kind == "sun":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
        for i in range(8):
            angle = i * 45
            import math
            rad = math.radians(angle)
            x1 = cx + math.cos(rad) * (r + 4)
            y1 = cy + math.sin(rad) * (r + 4)
            x2 = cx + math.cos(rad) * (r + 11)
            y2 = cy + math.sin(rad) * (r + 11)
            draw.line((x1, y1, x2, y2), fill=0, width=3)
        return

    if kind == "partly":
        draw.ellipse((cx + r // 2 - 4, cy - r - 4, cx + r + 12, cy + 8), outline=0, width=3)

    # Nuage blanc avec contour noir net
    cloud_box = (cx - r - 8, cy - 4, cx + r + 8, cy + r + 6)
    draw.rounded_rectangle(cloud_box, radius=10, fill=255, outline=0, width=3)
    draw.ellipse((cx - r - 2, cy - r - 4, cx + 4, cy + r - 2), fill=255, outline=0, width=3)
    draw.ellipse((cx - 4, cy - r + 2, cx + r + 2, cy + r), fill=255, outline=0, width=3)
    draw.rectangle((cx - r - 5, cy, cx + r + 5, cy + r + 4), fill=255)
    draw.line((cx - r - 7, cy + r + 6, cx + r + 7, cy + r + 6), fill=0, width=3)

    if kind in ("rain", "storm"):
        base_y = cy + r + 12
        for dx in (-12, 0, 12):
            draw.line((cx + dx + 3, base_y, cx + dx - 3, base_y + 10), fill=0, width=3)
    elif kind == "snow":
        base_y = cy + r + 14
        for dx in (-12, 0, 12):
            draw.ellipse((cx + dx - 3, base_y - 3, cx + dx + 3, base_y + 3), fill=0)

    if kind == "storm":
        pts = [(cx + 2, cy + r + 8), (cx - 6, cy + r + 18), (cx + 2, cy + r + 18), (cx - 5, cy + r + 28)]
        draw.line(pts, fill=0, width=3)


def build_dashboard(data: dict) -> Image.Image:
    img = Image.new("L", (WIDTH, HEIGHT), color=255)
    draw = ImageDraw.Draw(img)

    font_header = load_font(20, bold=True)
    font_temp = load_font(86, bold=True)
    font_cond = load_font(26, bold=True)
    font_meta = load_font(18, bold=False)
    font_sec = load_font(20, bold=True)
    font_hour = load_font(17, bold=False)
    font_htemp = load_font(22, bold=True)
    font_pop = load_font(16, bold=False)
    font_day = load_font(22, bold=True)
    font_dmeta = load_font(18, bold=False)

    now = datetime.datetime.now()
    current = data["current"]
    temp_now = round(current["temperature_2m"])
    feels_now = round(current["apparent_temperature"])
    hum_now = round(current["relative_humidity_2m"])
    wind_now = round(current["wind_speed_10m"])
    code_now = int(current["weather_code"])
    label_now = WMO_LABELS_FR.get(code_now, f"Code {code_now}")

    # Bandeau supérieur noir
    draw.rectangle((0, 0, WIDTH, 58), fill=0)
    draw.text((24, 18), CITY_LABEL, fill=255, font=font_header)
    stamp = now.strftime("%d/%m %H:%M")
    stamp_w = draw.textbbox((0, 0), stamp, font=font_header)[2]
    draw.text((WIDTH - 24 - stamp_w, 18), stamp, fill=255, font=font_header)

    # Bloc météo actuelle
    draw.text((24, 92), f"{temp_now}°", fill=0, font=font_temp)
    draw.text((190, 102), label_now, fill=0, font=font_cond)
    draw.text((190, 142), f"Ressenti {feels_now}°  |  Hum {hum_now}%", fill=0, font=font_meta)
    draw.text((190, 172), f"Vent {wind_now} km/h", fill=0, font=font_meta)
    draw_weather_icon(draw, 515, 136, 76, code_now)

    draw.line((24, 232, WIDTH - 24, 232), fill=0, width=3)

    # Section Prochaines heures
    draw.text((24, 256), "PROCHAINES HEURES", fill=0, font=font_sec)

    hourly = data["hourly"]
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    pops = hourly["precipitation_probability"]
    codes = hourly["weather_code"]

    now_iso = now.strftime("%Y-%m-%dT%H:00")
    start_idx = 0
    for i, t in enumerate(times):
        if t >= now_iso:
            start_idx = i
            break

    slots = []
    for offset in range(0, 12, 2):
        idx = min(start_idx + offset, len(times) - 1)
        slots.append((times[idx][11:16], round(temps[idx]), round(pops[idx]), int(codes[idx])))

    col_w = (WIDTH - 48) / len(slots)
    for i, (hhmm, t_val, pop_val, c_val) in enumerate(slots):
        cx = int(24 + (i + 0.5) * col_w)
        hw = draw.textbbox((0, 0), hhmm, font=font_hour)[2]
        draw.text((cx - hw // 2, 296), hhmm, fill=0, font=font_hour)

        # Icône un peu plus compacte + espace clair avant la température
        draw_weather_icon(draw, cx, 354, 48, c_val)

        t_str = f"{t_val}°"
        tw = draw.textbbox((0, 0), t_str, font=font_htemp)[2]
        draw.text((cx - tw // 2, 408), t_str, fill=0, font=font_htemp)

        p_str = f"{pop_val}%"
        pw = draw.textbbox((0, 0), p_str, font=font_pop)[2]
        draw.text((cx - pw // 2, 438), p_str, fill=0, font=font_pop)

    draw.line((24, 482, WIDTH - 24, 482), fill=0, width=3)

    # Section Prochains jours
    draw.text((24, 506), "PROCHAINS JOURS", fill=0, font=font_sec)

    daily = data["daily"]
    card_top = 544
    card_h = 74
    gap = 10

    for i in range(1, 4):
        if i >= len(daily["time"]):
            break
        y0 = card_top + (i - 1) * (card_h + gap)
        y1 = y0 + card_h
        draw.rectangle((24, y0, WIDTH - 24, y1), outline=0, width=2, fill=255)

        dt = datetime.date.fromisoformat(daily["time"][i])
        day_label = f"{DAYS_FR[dt.weekday()]} {dt.strftime('%d/%m')}"
        d_code = int(daily["weather_code"][i])
        d_label = WMO_LABELS_FR.get(d_code, f"Code {d_code}")
        tmin = round(daily["temperature_2m_min"][i])
        tmax = round(daily["temperature_2m_max"][i])
        pmax = round(daily["precipitation_probability_max"][i])

        draw_weather_icon(draw, 64, y0 + card_h // 2 - 4, 46, d_code)
        draw.text((108, y0 + 10), f"{day_label}  —  {d_label}", fill=0, font=font_day)
        draw.text((108, y0 + 42), f"Min {tmin}° / Max {tmax}°  —  Pluie max {pmax}%", fill=0, font=font_dmeta)

    return img


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    data = fetch_weather()
    img = build_dashboard(data)
    img.save(OUTPUT_PATH, format="PNG", optimize=True)


if __name__ == "__main__":
    main()
