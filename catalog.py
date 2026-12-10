# catalog.py

PRODUCTS = [
    {"name": "Кровать SleepOn Lux", "price": "25,000тг", "description": "Элитная двуспальная кровать."},
    {"name": "Матрас SleepOn Comfort", "price": "12,000тг", "description": "Ортопедический матрас для комфортного сна."},
    {"name": "Подушка SleepOn Soft", "price": "1,500тг", "description": "Мягкая подушка с памятью формы."}
]

def get_catalog():
    return "\n\n".join(
        [f"🛏 {p['name']}\nЦена: {p['price']}\nОписание: {p['description']}" for p in PRODUCTS]
    )
