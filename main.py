import tkinter as tk
import math
import random
import heapq

# ==========================================================
# WSN TABANLI VERİ MERKEZİ 2.5D CANLI AĞ SİMÜLASYONU
# ==========================================================

WIDTH, HEIGHT = 1280, 800
PANEL_W = 320

FIELD_X1, FIELD_Y1 = 360, 70
FIELD_X2, FIELD_Y2 = 1180, 700

AREA_SIZE = 100
NUM_SENSORS = 36

COMM_RANGE = 34
BASE_STATION = (50, 105)

INITIAL_ENERGY = 100.0
TEMP_THRESHOLD = 32.0

RSSI_REF = -40
PATH_LOSS_EXPONENT = 2.2
MIN_RSSI = -85

E_TX_BASE = 0.15
E_TX_DISTANCE = 0.004
E_RX = 0.08

PACKET_SPEED = 0.06

random.seed(42)

root = tk.Tk()
root.title("WSN 2.5D Canlı Ağ Simülasyonu | Veri Merkezi Kablosuz Sensör Ağı")

canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#e8eef7")
canvas.pack()

paused = False
simulation_step = 0

packets = []
active_paths = []
last_event_nodes = []

server_racks = [
    (25, 30, 10),
    (70, 35, 12),
    (40, 70, 9),
    (75, 75, 11),
]

stats = {
    "generated": 0,
    "delivered": 0,
    "failed": 0,
    "alive": NUM_SENSORS,
    "avg_energy": INITIAL_ENERGY,
    "avg_temp": 24.0,
    "pdr": 0.0,
    "cooling_events": 0,
}


# ==========================================================
# KOORDİNAT DÖNÜŞÜMÜ
# ==========================================================

def map_x(x):
    return FIELD_X1 + (x / AREA_SIZE) * (FIELD_X2 - FIELD_X1)


def map_y(y):
    return FIELD_Y2 - (y / 110) * (FIELD_Y2 - FIELD_Y1)


def screen_pos(pos):
    x, y = pos
    return map_x(x), map_y(y)


# ==========================================================
# ISI MODELİ
# ==========================================================

def temperature_at(x, y, t):
    temp = 24.0
    time_effect = 2.0 * math.sin(t / 24)

    for sx, sy, power in server_racks:
        d = math.sqrt((x - sx) ** 2 + (y - sy) ** 2)
        temp += (power + time_effect) * math.exp(-d / 15)

    temp += random.uniform(-0.25, 0.25)
    return temp


# ==========================================================
# SENSÖR OLUŞTURMA
# ==========================================================

def create_sensors():
    sensors = {}

    for i in range(NUM_SENSORS):
        x = random.randint(8, AREA_SIZE - 8)
        y = random.randint(8, AREA_SIZE - 8)

        sensors[i] = {
            "id": i,
            "pos": (x, y),
            "energy": INITIAL_ENERGY,
            "temperature": 24.0,
            "alive": True,
            "generated": 0,
            "delivered": 0,
            "failed": 0,
        }

    return sensors


sensors = create_sensors()


# ==========================================================
# KABLOSUZ AĞ MODELİ
# ==========================================================

def distance(p1, p2):
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def calculate_rssi(d):
    d = max(d, 1)
    return RSSI_REF - 10 * PATH_LOSS_EXPONENT * math.log10(d)


def packet_loss_probability(rssi):
    if rssi >= -60:
        return 0.05
    elif rssi >= -70:
        return 0.15
    elif rssi >= -80:
        return 0.35
    return 0.60


def tx_energy(d):
    return E_TX_BASE + E_TX_DISTANCE * (d ** 2)


def build_network():
    graph = {}
    alive_nodes = [i for i, s in sensors.items() if s["alive"]]

    for i in alive_nodes:
        graph[i] = []

    graph["BS"] = []

    for i in alive_nodes:
        for j in alive_nodes:
            if i < j:
                d = distance(sensors[i]["pos"], sensors[j]["pos"])
                rssi = calculate_rssi(d)

                if d <= COMM_RANGE and rssi >= MIN_RSSI:
                    loss = packet_loss_probability(rssi)
                    cost = d * (1 + loss)
                    graph[i].append((j, cost, d, rssi))
                    graph[j].append((i, cost, d, rssi))

        d_bs = distance(sensors[i]["pos"], BASE_STATION)
        rssi_bs = calculate_rssi(d_bs)

        if d_bs <= COMM_RANGE and rssi_bs >= MIN_RSSI:
            loss_bs = packet_loss_probability(rssi_bs)
            cost_bs = d_bs * (1 + loss_bs)
            graph[i].append(("BS", cost_bs, d_bs, rssi_bs))
            graph["BS"].append((i, cost_bs, d_bs, rssi_bs))

    return graph


def shortest_path(graph, start, target="BS"):
    queue = [(0, start, [])]
    visited = set()

    while queue:
        cost, node, path = heapq.heappop(queue)

        if node in visited:
            continue

        visited.add(node)
        path = path + [node]

        if node == target:
            return path

        for neighbor, edge_cost, d, rssi in graph.get(node, []):
            if neighbor not in visited:
                heapq.heappush(queue, (cost + edge_cost, neighbor, path))

    return None


# ==========================================================
# PAKET İLETİMİ
# ==========================================================

def create_packet(path, success):
    if not path or len(path) < 2:
        return

    packets.append({
        "path": path,
        "segment": 0,
        "progress": 0.0,
        "success": success,
        "color": "#22c55e" if success else "#ef4444"
    })


def transmit_packet(graph, source):
    path = shortest_path(graph, source, "BS")

    if not path:
        sensors[source]["failed"] += 1
        stats["failed"] += 1
        return

    success = True

    for k in range(len(path) - 1):
        current = path[k]
        next_node = path[k + 1]

        edge_data = None

        for nb, cost, d, rssi in graph[current]:
            if nb == next_node:
                edge_data = (d, rssi)
                break

        if edge_data is None:
            success = False
            break

        d, rssi = edge_data
        loss_prob = packet_loss_probability(rssi)

        if current != "BS":
            sensors[current]["energy"] -= tx_energy(d)

        if next_node != "BS":
            sensors[next_node]["energy"] -= E_RX

        if random.random() < loss_prob:
            success = False
            break

    for s in sensors.values():
        if s["energy"] <= 0:
            s["energy"] = 0
            s["alive"] = False

    if success:
        sensors[source]["delivered"] += 1
        stats["delivered"] += 1
    else:
        sensors[source]["failed"] += 1
        stats["failed"] += 1

    create_packet(path, success)

    active_paths.append(path)
    if len(active_paths) > 16:
        active_paths.pop(0)


# ==========================================================
# SİMÜLASYON ADIMI
# ==========================================================

def simulation_tick():
    global simulation_step, last_event_nodes

    graph = build_network()
    last_event_nodes = []

    for i, s in sensors.items():
        if not s["alive"]:
            continue

        x, y = s["pos"]
        s["temperature"] = temperature_at(x, y, simulation_step)

        if s["temperature"] >= TEMP_THRESHOLD:
            s["generated"] += 1
            stats["generated"] += 1
            stats["cooling_events"] += 1
            last_event_nodes.append(i)
            transmit_packet(graph, i)

    stats["alive"] = sum(1 for s in sensors.values() if s["alive"])
    stats["avg_energy"] = sum(s["energy"] for s in sensors.values()) / NUM_SENSORS
    stats["avg_temp"] = sum(s["temperature"] for s in sensors.values()) / NUM_SENSORS
    stats["pdr"] = (stats["delivered"] / stats["generated"] * 100) if stats["generated"] > 0 else 0

    simulation_step += 1


# ==========================================================
# PAKET ANİMASYONU
# ==========================================================

def update_packets():
    remaining = []

    for p in packets:
        p["progress"] += PACKET_SPEED

        if p["progress"] >= 1:
            p["progress"] = 0
            p["segment"] += 1

        if p["segment"] < len(p["path"]) - 1:
            remaining.append(p)

    packets[:] = remaining


def get_node_screen(node):
    if node == "BS":
        return screen_pos(BASE_STATION)

    return screen_pos(sensors[node]["pos"])


# ==========================================================
# ÇİZİM
# ==========================================================

def draw_background():
    canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#e8eef7", outline="")
    canvas.create_rectangle(0, 0, PANEL_W, HEIGHT, fill="#0f172a", outline="")
    canvas.create_rectangle(0, 0, PANEL_W, 94, fill="#111827", outline="")

    canvas.create_text(28, 34, anchor="w", text="WSN 2.5D", fill="#38bdf8", font=("Segoe UI", 24, "bold"))
    canvas.create_text(28, 68, anchor="w", text="CANLI KABLOSUZ AĞ SİMÜLASYONU", fill="white", font=("Segoe UI", 11, "bold"))


def draw_panel():
    cards = [
        ("Üretilen Paket", stats["generated"], "#f8fafc"),
        ("Başarılı Paket", stats["delivered"], "#22c55e"),
        ("Kayıp Paket", stats["failed"], "#ef4444"),
        ("PDR", f"%{stats['pdr']:.1f}", "#38bdf8"),
        ("Canlı Node", stats["alive"], "#facc15"),
        ("Ortalama Enerji", f"{stats['avg_energy']:.1f}", "#a78bfa"),
        ("Ortalama Sıcaklık", f"{stats['avg_temp']:.1f} °C", "#fb923c"),
        ("Soğutma Tetikleme", stats["cooling_events"], "#60a5fa"),
    ]

    y = 115
    for title, value, color in cards:
        canvas.create_rectangle(25, y, 290, y + 55, fill="#1e293b", outline="#334155", width=2)
        canvas.create_text(42, y + 19, anchor="w", text=title, fill="#94a3b8", font=("Segoe UI", 9))
        canvas.create_text(42, y + 43, anchor="w", text=str(value), fill=color, font=("Segoe UI", 14, "bold"))
        y += 63

    canvas.create_rectangle(25, 645, 290, 750, fill="#1e293b", outline="#334155", width=2)
    canvas.create_text(42, 670, anchor="w", text="Kontroller", fill="#94a3b8", font=("Segoe UI", 10))
    canvas.create_text(
        42, 700,
        anchor="w",
        text="Space: Duraklat / Devam\nR: Simülasyonu Sıfırla",
        fill="#e2e8f0",
        font=("Segoe UI", 10)
    )


def draw_floor():
    canvas.create_rectangle(FIELD_X1 + 12, FIELD_Y1 + 12, FIELD_X2 + 12, FIELD_Y2 + 12, fill="#cbd5e1", outline="")
    canvas.create_rectangle(FIELD_X1, FIELD_Y1, FIELD_X2, FIELD_Y2, fill="#f8fafc", outline="#64748b", width=3)

    for x in range(FIELD_X1, FIELD_X2, 40):
        canvas.create_line(x, FIELD_Y1, x, FIELD_Y2, fill="#e2e8f0")

    for y in range(FIELD_Y1, FIELD_Y2, 40):
        canvas.create_line(FIELD_X1, y, FIELD_X2, y, fill="#e2e8f0")

    canvas.create_text(
        FIELD_X1 + 22,
        FIELD_Y1 + 24,
        anchor="w",
        text="Veri Merkezi WSN Ağı — Multi-hop Kablosuz Veri İletimi",
        fill="#334155",
        font=("Segoe UI", 14, "bold")
    )


def draw_server_racks():
    for sx, sy, power in server_racks:
        x, y = screen_pos((sx, sy))

        canvas.create_rectangle(x - 17 + 7, y - 14 + 8, x + 17 + 7, y + 14 + 8, fill="#94a3b8", outline="")
        canvas.create_rectangle(x - 17, y - 14, x + 17, y + 14, fill="#2563eb", outline="#1e3a8a", width=2)
        canvas.create_rectangle(x - 17, y - 25, x + 17, y - 14, fill="#93c5fd", outline="#1e3a8a")
        canvas.create_text(x, y + 31, text="Rack", fill="#1e3a8a", font=("Segoe UI", 8, "bold"))


def energy_color(e):
    if e <= 0:
        return "#64748b"
    if e > 65:
        return "#22c55e"
    if e > 35:
        return "#facc15"
    return "#ef4444"


def draw_links(graph):
    for node, edges in graph.items():
        if node == "BS":
            continue

        x1, y1 = get_node_screen(node)

        for nb, cost, d, rssi in edges:
            if nb == "BS" or (isinstance(nb, int) and node < nb):
                x2, y2 = get_node_screen(nb)

                if rssi >= -65:
                    color = "#93c5fd"
                elif rssi >= -75:
                    color = "#facc15"
                else:
                    color = "#fb7185"

                canvas.create_line(x1, y1, x2, y2, fill=color, width=1, stipple="gray50")


def draw_active_paths():
    for path in active_paths:
        for i in range(len(path) - 1):
            x1, y1 = get_node_screen(path[i])
            x2, y2 = get_node_screen(path[i + 1])
            canvas.create_line(x1, y1, x2, y2, fill="#38bdf8", width=3)


def draw_sensors():
    for i, s in sensors.items():
        x, y = screen_pos(s["pos"])
        color = energy_color(s["energy"])

        if i in last_event_nodes:
            canvas.create_oval(x - 19, y - 19, x + 19, y + 19, outline="#fb923c", width=3)
            canvas.create_oval(x - 27, y - 27, x + 27, y + 27, outline="#fed7aa", width=2)

        canvas.create_oval(x - 12 + 6, y - 12 + 7, x + 12 + 6, y + 12 + 7, fill="#94a3b8", outline="")
        canvas.create_oval(x - 12, y - 12, x + 12, y + 12, fill=color, outline="#0f172a", width=2)

        canvas.create_rectangle(x - 9, y + 11, x + 9, y + 16, fill="#334155", outline="")

        canvas.create_text(x, y - 20, text=str(i), fill="#0f172a", font=("Segoe UI", 8, "bold"))

        ratio = max(0, min(s["energy"] / INITIAL_ENERGY, 1))
        canvas.create_rectangle(x - 12, y + 22, x + 12, y + 26, fill="#cbd5e1", outline="")
        canvas.create_rectangle(x - 12, y + 22, x - 12 + 24 * ratio, y + 26, fill=color, outline="")


def draw_base_station():
    x, y = screen_pos(BASE_STATION)

    canvas.create_oval(x - 22 + 7, y - 22 + 8, x + 22 + 7, y + 22 + 8, fill="#94a3b8", outline="")
    canvas.create_oval(x - 22, y - 22, x + 22, y + 22, fill="#ef4444", outline="#7f1d1d", width=3)
    canvas.create_text(x, y, text="BS", fill="white", font=("Segoe UI", 11, "bold"))
    canvas.create_text(x, y + 36, text="Base Station", fill="#7f1d1d", font=("Segoe UI", 9, "bold"))


def draw_packets():
    for p in packets:
        path = p["path"]
        seg = p["segment"]

        if seg >= len(path) - 1:
            continue

        x1, y1 = get_node_screen(path[seg])
        x2, y2 = get_node_screen(path[seg + 1])

        t = p["progress"]
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t

        canvas.create_oval(x - 6, y - 6, x + 6, y + 6, fill=p["color"], outline="white", width=2)


def draw_legend():
    x, y = FIELD_X2 - 230, FIELD_Y1 + 20

    canvas.create_rectangle(x, y, x + 205, y + 132, fill="#ffffff", outline="#cbd5e1", width=2)
    canvas.create_text(x + 15, y + 20, anchor="w", text="Gösterge", fill="#0f172a", font=("Segoe UI", 10, "bold"))

    items = [
        ("#22c55e", "Yüksek enerji node"),
        ("#facc15", "Orta enerji node"),
        ("#ef4444", "Düşük enerji node"),
        ("#64748b", "Ölü node"),
        ("#38bdf8", "Aktif multi-hop rota"),
    ]

    yy = y + 44
    for color, label in items:
        canvas.create_oval(x + 15, yy - 7, x + 29, yy + 7, fill=color, outline="#0f172a")
        canvas.create_text(x + 42, yy, anchor="w", text=label, fill="#334155", font=("Segoe UI", 9))
        yy += 19


def draw_frame():
    graph = build_network()

    draw_background()
    draw_panel()
    draw_floor()
    draw_server_racks()
    draw_links(graph)
    draw_active_paths()
    draw_sensors()
    draw_base_station()
    draw_packets()
    draw_legend()

    canvas.create_text(
        FIELD_X1 + 20,
        FIELD_Y2 + 28,
        anchor="w",
        text="Event-driven iletim: Sıcaklık eşiği aşan node paket üretir → RSSI tabanlı multi-hop rota ile BS’ye iletilir.",
        fill="#334155",
        font=("Segoe UI", 10, "bold")
    )


# ==========================================================
# KONTROLLER
# ==========================================================

def toggle_pause(event=None):
    global paused
    paused = not paused


def reset_simulation(event=None):
    global sensors, packets, active_paths, last_event_nodes, simulation_step, stats

    sensors = create_sensors()
    packets = []
    active_paths = []
    last_event_nodes = []
    simulation_step = 0

    stats = {
        "generated": 0,
        "delivered": 0,
        "failed": 0,
        "alive": NUM_SENSORS,
        "avg_energy": INITIAL_ENERGY,
        "avg_temp": 24.0,
        "pdr": 0.0,
        "cooling_events": 0,
    }


# ==========================================================
# ANA DÖNGÜ
# ==========================================================

def update():
    if not paused:
        simulation_tick()
        update_packets()

    draw_frame()
    root.after(85, update)


root.bind("<space>", toggle_pause)
root.bind("<r>", reset_simulation)
root.bind("<R>", reset_simulation)

update()
root.mainloop()