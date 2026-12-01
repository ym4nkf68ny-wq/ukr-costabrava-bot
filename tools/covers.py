from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
YEL = "#FFD700"

posts = [
    ("01_pryvit", "ЛАСКАВО ПРОСИМО", ["Українці", "Коста Брави"], "Документи · Робота · Житло · Події"),
    ("02_zakhyst", "ВАЖЛИВО", ["Тимчасовий захист", "до 4.03.2028"], "Що змінилось і кого це стосується"),
    ("03_rizdvo", "ГРУДЕНЬ", ["Різдво", "в Плая-де-Аро"], "10 · 12 · 15 грудня — куди піти"),
    ("04_transport", "ТРАНСПОРТ", ["Без машини:", "Барселона, аеропорт, Жирона"], "Автобуси Sarfa · ціни · час у дорозі"),
    ("05_konsultatsiia", "БЕЗКОШТОВНО", ["Консультація", "з документів"], "Для іноземців у Плая-де-Аро"),
    ("06_robota", "РОБОТА", ["Сезон 2027:", "шукай уже взимку"], "Вакансії · зарплати · де шукати"),
]


def bg(d):
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(0 + 10 * t), int(87 - 40 * t), int(183 - 70 * t)))
    # sun + sea motif on the right
    d.ellipse([930, 170, 1190, 430], fill=YEL)
    for y in range(400, H):
        t = y / H
        d.line([(900, y), (W, y)], fill=(int(0 + 10 * t), int(87 - 40 * t), int(183 - 70 * t)))
    for i, y in enumerate(range(425, 560, 24)):
        w = 200 - i * 30
        d.rounded_rectangle([1060 - w // 2, y, 1060 + w // 2, y + 9], 4, fill=YEL)
    d.polygon([(860, 400), (930, 340), (990, 365), (1040, 400)], fill="#0A2A4A")
    d.polygon([(1110, 400), (1180, 330), (1240, 355), (1280, 340), (1280, 400)], fill="#0A2A4A")


def fit(d, text, path, size, maxw):
    while size > 30:
        f = ImageFont.truetype(path, size)
        if d.textlength(text, font=f) <= maxw:
            return f
        size -= 4
    return ImageFont.truetype(path, size)


for name, tag, title, sub in posts:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    bg(d)
    x = 70
    ft = ImageFont.truetype(B, 34)
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle([x, 90, x + tw + 40, 150], 30, fill=YEL)
    d.text((x + 20, 100), tag, font=ft, fill="#0A2A4A")
    y = 200
    for line in title:
        f = fit(d, line, B, 92, 760)
        d.text((x + 3, y + 3), line, font=f, fill="#06203A")
        d.text((x, y), line, font=f, fill="white")
        y += f.size + 22
    fs = fit(d, sub, R, 38, 760)
    d.text((x, y + 20), sub, font=fs, fill=YEL)
    fb = ImageFont.truetype(B, 28)
    d.text((x, H - 70), "@ukr_costabrava", font=fb, fill="white")
    img.save(f"/home/claude/covers/{name}.png")
