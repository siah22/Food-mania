from django import template

register = template.Library()

# Maps product name keywords to food emojis used in the styled placeholder
FOOD_EMOJIS = {
    "wali wa nazi": "🥥🍚", "pilau": "🍚✨", "biriyani": "🍛",
    "wali mchuzi": "🍚🍲", "nyama choma": "🥩🔥", "mishkaki": "🍢",
    "kuku": "🍗", "mchuzi wa ng": "🥩🍲", "samaki": "🐟",
    "pweza": "🐙", "kamba": "🦐", "mchuzi wa kunde": "🫘🥘",
    "supu ya ndizi": "🍌🍲", "mchuzi wa mbaazi": "🫘",
    "supu ya nyama": "🍖🍲", "chipsi mayai": "🍟🥚",
    "mandazi": "🍩", "vitumbua": "🥞", "samosa": "🥟",
    "bamia": "🥦🍲", "mchicha": "🥬", "dengu": "🍛",
    "ndizi kaanga": "🍌", "embe": "🥭", "nanasi": "🍍",
    "tangawizi": "🫚🥤", "uji": "🥣", "soda": "🥤",
    "kaimati": "🍡", "kashata": "🍬", "tamu tamu": "🍮",
}

CATEGORY_EMOJIS = {
    "rice": "🍚", "meat": "🥩", "seafood": "🐟",
    "stew": "🍲", "soup": "🍜", "snack": "🍟",
    "street": "🌯", "vegetarian": "🥗", "drink": "🥤", "dessert": "🍮",
}

@register.filter
def food_image(product):
    if product.image:
        return product.image.url
    return ""   # empty = use CSS emoji card

@register.filter
def food_emoji(product):
    name = product.name.lower()
    for key, emoji in FOOD_EMOJIS.items():
        if key in name:
            return emoji
    cat = product.category.name.lower()
    for key, emoji in CATEGORY_EMOJIS.items():
        if key in cat:
            return emoji
    return "🍽️"

@register.filter
def food_color(product):
    """Unique gradient per category."""
    colors = [
        ("135deg,#1a3a2a,#2d5a3d", "#4CAF50"),  # green
        ("135deg,#3a1a1a,#5a2d2d", "#E84242"),  # red
        ("135deg,#1a2a3a,#2d3d5a", "#4287E8"),  # blue
        ("135deg,#3a2a1a,#5a3d2d", "#E8A042"),  # orange
        ("135deg,#2a1a3a,#3d2d5a", "#8042E8"),  # purple
        ("135deg,#1a3a3a,#2d5a5a", "#42E8D4"),  # teal
        ("135deg,#3a3a1a,#5a5a2d", "#D4E842"),  # yellow
        ("135deg,#3a1a3a,#5a2d5a", "#E842C8"),  # pink
    ]
    idx = hash(product.category.name) % len(colors)
    return colors[idx]
