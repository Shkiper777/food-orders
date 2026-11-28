#!/usr/bin/env python3
"""Генератор схемы C4: из одного описания делает docs/architecture.drawio (3 страницы)
и PNG (docs/architecture.png + по одному файлу на уровень).

Запуск из корня проекта:  python3 docs/build_diagrams.py
Для PNG нужен Playwright + Chromium; без него создаётся только .drawio и .svg.
"""
import html
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))

# Цвета по палитре C4
COL = {
    "person":    ("#08427B", "#073B6F", "#FFFFFF"),
    "system":    ("#1168BD", "#0B4884", "#FFFFFF"),
    "container": ("#438DD5", "#3C7FC0", "#FFFFFF"),
    "component": ("#85BBF0", "#5D82A8", "#000000"),
    "db":        ("#438DD5", "#3C7FC0", "#FFFFFF"),
}


def node(id, kind, x, y, w, h, name, tech, desc):
    return dict(id=id, kind=kind, x=x, y=y, w=w, h=h, name=name, tech=tech, desc=desc)


def edge(a, af, b, bf, label, lo=(0, 0)):
    """af/bf - точка выхода/входа в долях ширины и высоты блока (0..1)."""
    return dict(a=a, af=af, b=b, bf=bf, label=label, lo=lo)


# ---------------------------------------------------------------- Уровень 1: Context
CONTEXT = dict(
    key="context", title="Уровень 1. System Context: Система заказа еды", w=1230, h=560,
    boundary=None,
    nodes=[
        node("cust", "person", 30, 300, 220, 120, "Клиент", "[Person]",
             "Смотрит меню, оформляет заказ и следит за его статусом"),
        node("cook", "person", 980, 300, 220, 120, "Повар", "[Person]",
             "Видит заказы на кухне и отмечает, что готовится и что готово"),
        node("mgr", "person", 510, 30, 220, 120, "Менеджер", "[Person]",
             "Ведёт меню: добавляет блюда, меняет цены и доступность"),
        node("sys", "system", 470, 290, 300, 150, "Система заказа еды", "[Software System]",
             "Принимает заказы, считает сумму по меню, передаёт заказ на кухню и хранит данные"),
    ],
    edges=[
        edge("cust", (1, .5), "sys", (0, .5), "Оформляет заказ,\nсмотрит статус\n[HTTP/JSON]"),
        edge("cook", (0, .5), "sys", (1, .5), "Берёт заказы в работу\n[HTTP/JSON]"),
        edge("mgr", (.5, 1), "sys", (.5, 0), "Управляет меню\n[HTTP/JSON]"),
    ],
    notes="Работа через веб-интерфейс (frontend); для проверки API также curl и Postman.",
)

# ---------------------------------------------------------------- Уровень 2: Container
CONTAINER = dict(
    key="container", title="Уровень 2. Container: контейнеры Docker Compose", w=1300, h=960,
    boundary=dict(x=20, y=190, w=1260, h=750,
                  label="Система заказа еды: Docker Compose, сеть food-net"),
    nodes=[
        node("mgr", "person", 50, 30, 220, 100, "Менеджер", "[Person]", "Ведёт меню"),
        node("cust", "person", 540, 30, 220, 100, "Клиент", "[Person]", "Заказывает еду"),
        node("cook", "person", 1010, 30, 220, 100, "Повар", "[Person]", "Готовит заказы"),
        node("front", "container", 520, 235, 260, 120, "frontend", "[Container: nginx, HTML/JS, :8080]",
             "Веб-страница и прокси: /api/menu, /api/orders, /api/kitchen"),
        node("menu", "container", 50, 440, 260, 130, "menu-service", "[Container: Java 21, Spring Boot, :8081]",
             "Каталог блюд: название, цена, доступность"),
        node("order", "container", 520, 440, 260, 130, "order-service", "[Container: Java 21, Spring Boot, :8082]",
             "Приём заказов, расчёт суммы, статусы заказа"),
        node("kitchen", "container", 990, 440, 260, 130, "kitchen-service", "[Container: Java 21, Spring Boot, :8083]",
             "Очередь заказов на кухне и статусы готовки"),
        node("db", "db", 400, 790, 500, 110, "db", "[Container: PostgreSQL 16, volume db_data]",
             "База app: таблицы dishes, orders, order_items, kitchen_tickets"),
    ],
    edges=[
        edge("mgr", (.5, 1), "front", (0, .3), "Браузер\n[HTTP]", (-20, 25)),
        edge("cust", (.5, 1), "front", (.5, 0), "Браузер\n[HTTP]"),
        edge("cook", (.5, 1), "front", (1, .3), "Браузер\n[HTTP]", (20, 25)),
        edge("front", (.1, 1), "menu", (.5, 0), "/api/menu\n[HTTP/JSON]", (-30, 10)),
        edge("front", (.5, 1), "order", (.5, 0), "/api/orders\n[HTTP/JSON]"),
        edge("front", (.9, 1), "kitchen", (.5, 0), "/api/kitchen\n[HTTP/JSON]", (30, 10)),
        edge("order", (0, .5), "menu", (1, .5), "GET /dishes/{id}\n[HTTP/JSON]"),
        edge("order", (1, .3), "kitchen", (0, .3), "POST /tickets\n[HTTP/JSON]", (0, -10)),
        edge("kitchen", (0, .75), "order", (1, .75), "PUT /orders/{id}/status\n[HTTP/JSON]", (0, 14)),
        edge("menu", (.5, 1), "db", (.12, 0), "таблица dishes\n[JDBC]", (-35, 0)),
        edge("order", (.5, 1), "db", (.5, 0), "orders, order_items\n[JDBC]", (62, 0)),
        edge("kitchen", (.5, 1), "db", (.88, 0), "kitchen_tickets\n[JDBC]", (45, 0)),
    ],
    notes=None,
)

# ---------------------------------------------------------------- Уровень 3: Component
COMPONENT = dict(
    key="component", title="Уровень 3. Component: внутри order-service", w=1300, h=820,
    boundary=dict(x=20, y=205, w=1060, h=380, label="order-service [Container: Java 21, Spring Boot]"),
    nodes=[
        node("cust", "container", 40, 40, 220, 100, "frontend", "[Container: nginx, HTML/JS]", "Оформляет заказ"),
        node("kitchen", "container", 420, 40, 260, 100, "kitchen-service", "[Container]",
             "Меняет статус заказа"),
        node("ctrl", "component", 60, 270, 240, 120, "OrderController", "[Component: Spring @RestController]",
             "REST: /orders, /orders/{id}, /orders/{id}/status"),
        node("svc", "component", 420, 270, 240, 120, "OrderService", "[Component: Spring @Service]",
             "Логика заказа: проверка блюд, сумма, отправка на кухню"),
        node("kc", "component", 780, 230, 260, 100, "KitchenClient", "[Component: RestClient]",
             "POST /tickets в kitchen-service"),
        node("mc", "component", 780, 410, 260, 100, "MenuClient", "[Component: RestClient]",
             "GET /dishes/{id} в menu-service"),
        node("repo", "component", 420, 440, 240, 110, "OrderRepository", "[Component: Spring Data JPA]",
             "Хранение FoodOrder и OrderItem"),
        node("menu", "container", 780, 660, 260, 100, "menu-service", "[Container]", "Каталог блюд"),
        node("db", "db", 400, 660, 280, 100, "db", "[Container: PostgreSQL 16]", "Таблицы orders, order_items"),
    ],
    edges=[
        edge("cust", (.3, 1), "ctrl", (.3, 0), "POST /orders,\nGET /orders/{id}", (-5, 0)),
        edge("kitchen", (.1, 1), "ctrl", (.9, 0), "PUT /orders/{id}/status", (60, 0)),
        edge("ctrl", (1, .5), "svc", (0, .5), "вызывает", (0, -10)),
        edge("svc", (1, .25), "kc", (0, .5), "отправляет\nзаказ на кухню", (0, -12)),
        edge("svc", (1, .75), "mc", (0, .5), "узнаёт цену\nи доступность", (0, 14)),
        edge("svc", (.5, 1), "repo", (.5, 0), "сохраняет\nи читает", (45, 0)),
        edge("kc", (.5, 0), "kitchen", (1, .5), "POST /tickets\n[HTTP/JSON]", (35, 0)),
        edge("mc", (.5, 1), "menu", (.5, 0), "GET /dishes/{id}\n[HTTP/JSON]", (60, 0)),
        edge("repo", (.5, 1), "db", (.5, 0), "[JDBC]", (30, 0)),
    ],
    notes=None,
)

DIAGRAMS = [CONTEXT, CONTAINER, COMPONENT]
PAGE_NAMES = {"context": "1. Context", "container": "2. Container", "component": "3. Component (order-service)"}


# ---------------------------------------------------------------- геометрия
def pt(n, f):
    return n["x"] + n["w"] * f[0], n["y"] + n["h"] * f[1]


def by_id(d):
    return {n["id"]: n for n in d["nodes"]}


# ---------------------------------------------------------------- SVG
def wrap(text, width_px, size):
    """Грубый перенос по ширине (средний символ ~0.55 * size)."""
    maxc = max(8, int(width_px / (size * 0.56)))
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            if len(line) + len(word) + (1 if line else 0) <= maxc:
                line = (line + " " + word).strip()
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def svg_text(lines, cx, y0, size, fill, weight="normal", lh=1.25):
    s = ""
    for i, ln in enumerate(lines):
        s += (f'<text x="{cx}" y="{y0 + i * size * lh:.1f}" text-anchor="middle" font-size="{size}" '
              f'font-weight="{weight}" fill="{fill}">{html.escape(ln)}</text>')
    return s


def to_svg(d):
    W, H = d["w"], d["h"]
    nodes = by_id(d)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="DejaVu Sans, Arial, sans-serif">',
         '<defs><marker id="arr" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
         '<path d="M0,0 L10,4 L0,8 z" fill="#444"/></marker></defs>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    b = d["boundary"]
    if b:
        s.append(f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" fill="none" '
                 f'stroke="#666" stroke-width="2" stroke-dasharray="8 6" rx="6"/>')
        s.append(f'<text x="{b["x"] + 14}" y="{b["y"] + b["h"] - 12}" font-size="14" font-weight="bold" '
                 f'fill="#444">{html.escape(b["label"])}</text>')
    for n in d["nodes"]:
        fill, stroke, fg = COL[n["kind"]]
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        if n["kind"] == "db":
            ry = 14
            s.append(f'<path d="M{x},{y + ry} A{w / 2},{ry} 0 0 1 {x + w},{y + ry} V{y + h - ry} '
                     f'A{w / 2},{ry} 0 0 1 {x},{y + h - ry} Z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
            s.append(f'<path d="M{x},{y + ry} A{w / 2},{ry} 0 0 0 {x + w},{y + ry}" fill="none" '
                     f'stroke="{stroke}" stroke-width="2"/>')
            top = y + ry * 2
        else:
            s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
                     f'stroke="{stroke}" stroke-width="2"/>')
            top = y + 8
        cx = x + w / 2
        name_l = wrap(n["name"], w - 16, 16)
        tech_l = wrap(n["tech"], w - 16, 11)
        desc_l = wrap(n["desc"], w - 20, 12)
        total = len(name_l) * 20 + len(tech_l) * 14 + len(desc_l) * 15 + 6
        avail = h - (top - y) - 6
        yy = top + max(0, (avail - total) / 2) + 15
        s.append(svg_text(name_l, cx, yy, 16, fg, "bold"));       yy += len(name_l) * 20
        s.append(svg_text(tech_l, cx, yy - 2, 11, fg));           yy += len(tech_l) * 14 + 4
        s.append(svg_text(desc_l, cx, yy, 12, fg))
    for e in d["edges"]:
        (x1, y1), (x2, y2) = pt(nodes[e["a"]], e["af"]), pt(nodes[e["b"]], e["bf"])
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#444" stroke-width="1.6" '
                 f'marker-end="url(#arr)"/>')
        lines = e["label"].split("\n")
        mx, my = (x1 + x2) / 2 + e["lo"][0], (y1 + y2) / 2 + e["lo"][1]
        wpx = max(len(t) for t in lines) * 6.6 + 10
        hpx = len(lines) * 15 + 4
        s.append(f'<rect x="{mx - wpx / 2:.1f}" y="{my - hpx / 2:.1f}" width="{wpx:.1f}" height="{hpx}" '
                 f'fill="#fff" fill-opacity="0.92"/>')
        s.append(svg_text(lines, mx, my - hpx / 2 + 14, 12, "#222"))
    if d.get("notes"):
        s.append(f'<text x="20" y="{H - 14}" font-size="12" fill="#555">{html.escape(d["notes"])}</text>')
    s.append("</svg>")
    return "\n".join(s)


# ---------------------------------------------------------------- draw.io
def label_html(n):
    return (f"<b>{escape(n['name'])}</b><br><font style=\"font-size:10px\">{escape(n['tech'])}</font>"
            f"<br><br>{escape(n['desc'])}")


def to_drawio_page(d, idx):
    nodes = by_id(d)
    c = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    b = d["boundary"]
    if b:
        c.append(f'<mxCell id="b{idx}" value="{escape(b["label"], {chr(34): "&quot;"})}" '
                 f'style="rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;dashPattern=8 6;'
                 f'strokeColor=#666666;strokeWidth=2;verticalAlign=bottom;align=left;spacingLeft=14;'
                 f'spacingBottom=6;fontStyle=1;fontSize=13;fontColor=#444444;" vertex="1" parent="1">'
                 f'<mxGeometry x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" as="geometry"/></mxCell>')
    for n in d["nodes"]:
        fill, stroke, fg = COL[n["kind"]]
        shape = "shape=cylinder3;boundedLbl=1;size=14;" if n["kind"] == "db" else "rounded=1;arcSize=8;"
        style = (f"{shape}whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};fontColor={fg};"
                 f"strokeWidth=2;fontSize=12;")
        val = escape(label_html(n), {'"': "&quot;"})
        c.append(f'<mxCell id="{n["id"]}{idx}" value="{val}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" as="geometry"/></mxCell>')
    for i, e in enumerate(d["edges"]):
        val = escape(e["label"].replace("\n", "<br>"), {'"': "&quot;"})
        style = (f"endArrow=block;endFill=1;html=1;rounded=0;strokeColor=#444444;strokeWidth=1.6;fontSize=11;"
                 f"labelBackgroundColor=#FFFFFF;exitX={e['af'][0]};exitY={e['af'][1]};exitPerimeter=0;"
                 f"entryX={e['bf'][0]};entryY={e['bf'][1]};entryPerimeter=0;")
        geo = '<mxGeometry relative="1" as="geometry">'
        if e["lo"] != (0, 0):
            geo += f'<mxPoint x="{e["lo"][0]}" y="{e["lo"][1]}" as="offset"/>'
        geo += "</mxGeometry>"
        c.append(f'<mxCell id="e{idx}_{i}" value="{val}" style="{style}" edge="1" parent="1" '
                 f'source="{e["a"]}{idx}" target="{e["b"]}{idx}">{geo}</mxCell>')
    title = (f'<mxCell id="t{idx}" value="{escape(d["title"])}" style="text;html=1;align=left;fontSize=16;'
             f'fontStyle=1;" vertex="1" parent="1"><mxGeometry x="20" y="4" width="900" height="26" as="geometry"/></mxCell>')
    c.append(title)
    return (f'<diagram id="{d["key"]}" name="{escape(PAGE_NAMES[d["key"]])}"><mxGraphModel dx="1200" dy="800" '
            f'grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" '
            f'pageScale="1" pageWidth="{d["w"]}" pageHeight="{d["h"]}" math="0" shadow="0"><root>'
            + "".join(c) + "</root></mxGraphModel></diagram>")


def main():
    pages = "".join(to_drawio_page(d, i) for i, d in enumerate(DIAGRAMS))
    with open(os.path.join(HERE, "architecture.drawio"), "w", encoding="utf-8") as f:
        f.write('<mxfile host="app.diagrams.net">' + pages + "</mxfile>\n")
    svgs = {}
    for d in DIAGRAMS:
        svgs[d["key"]] = to_svg(d)
        with open(os.path.join(HERE, f"c4-{d['key']}.svg"), "w", encoding="utf-8") as f:
            f.write(svgs[d["key"]])
    print("drawio + svg written")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright не найден: PNG не создан")
        return
    body = "".join(f'<div style="margin:0 0 24px">{svgs[d["key"]]}</div>' for d in DIAGRAMS)
    page_html = (f'<html><body style="margin:0;background:#fff;width:1300px">'
                 f'<div style="font:bold 22px DejaVu Sans,Arial;padding:14px 20px">'
                 f'Food Order System: архитектура C4 (Context, Container, Component)</div>{body}</body></html>')
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1300, "height": 900}, device_scale_factor=2)
        for d in DIAGRAMS:
            pg.set_content(f'<html><body style="margin:0">{svgs[d["key"]]}</body></html>')
            pg.set_viewport_size({"width": d["w"], "height": d["h"]})
            pg.screenshot(path=os.path.join(HERE, f"c4-{d['key']}.png"))
        pg.set_viewport_size({"width": 1300, "height": 900})
        pg.set_content(page_html)
        pg.screenshot(path=os.path.join(HERE, "architecture.png"), full_page=True)
        br.close()
    print("png written")


if __name__ == "__main__":
    main()
