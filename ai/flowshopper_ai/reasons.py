# Phrases d'explication courtes, réutilisées par toutes les fonctions (P1)

# Longueur maximale d'une raison : elle doit se lire d'un coup d'œil sur une carte
MAX_LENGTH = 80

# Noms français des rayons du catalogue (sous-catégories), pour parler simplement au villageois
AISLE_NAMES = {
    "Bakery": "boulangerie",
    "Dairy & Eggs": "produits laitiers et œufs",
    "Frozen": "surgelés",
    "Fruits & Vegetables": "fruits et légumes",
    "Meat & Fish": "viande et poisson",
    "Pantry": "épicerie",
    "Snacks & Sweets": "biscuits et douceurs",
    "Juices & Smoothies": "jus et smoothies",
    "Water & Soft Drinks": "eaux et boissons",
    "Cleaning": "entretien",
    "Paper & Kitchen": "papier et cuisine",
    "Hair & Body": "soins du corps",
    "Hygiene": "hygiène",
    "Oral Care": "soins dentaires",
    "Baby": "bébé",
    "Pet": "animaux",
    "Food": "alimentation",
    "Beverages": "boissons",
    "Household": "maison",
    "Personal Care": "soins",
}


# --- Outils communs ---

def aisle_name(category: str) -> str:
    """Nom français d'un rayon ; un rayon inconnu garde son nom d'origine."""
    return AISLE_NAMES.get(category, category)


def _sentence(*parts: str) -> str:
    """Assemble des morceaux de phrase, majuscule au début, et coupe si c'est trop long."""
    text = ", ".join(p.strip() for p in parts if p and p.strip())
    if not text:
        return ""
    text = text[0].upper() + text[1:]
    if len(text) > MAX_LENGTH:
        text = text[: MAX_LENGTH - 1].rstrip(" ,") + "…"
    return text


def _every(days: float) -> str:
    """Fréquence en mots simples : « toutes les semaines », « tous les 10 jours »…"""
    days = round(days)
    if days <= 1:
        return "tous les jours"
    if 6 <= days <= 8:
        return "toutes les semaines"
    if 13 <= days <= 16:
        return "toutes les deux semaines"
    if 28 <= days <= 32:
        return "tous les mois"
    return f"tous les {days} jours"


# --- Populaires et habituels (baseline) ---

def usual_reason(times_bought: int, last_orders: int) -> str:
    """Ex. « Dans 8 de vos 10 dernières commandes »."""
    if last_orders <= 1:
        return _sentence("dans votre dernière commande")
    if times_bought >= last_orders:
        return _sentence(f"dans toutes vos {last_orders} dernières commandes")
    return _sentence(f"dans {times_bought} de vos {last_orders} dernières commandes")


def bought_before_reason(times_bought: int) -> str:
    """Ex. « Vous l'avez déjà acheté 3 fois », quand il n'est plus dans les dernières commandes."""
    if times_bought <= 1:
        return _sentence("vous l'avez déjà acheté")
    return _sentence(f"vous l'avez déjà acheté {times_bought} fois")


def popular_reason(category: str | None = None, n_villagers: int | None = None) -> str:
    """Ex. « Populaire sur l'île », « Populaire au rayon boulangerie » ou « Acheté par 312 villageois »."""
    if n_villagers:
        where = f" au rayon {aisle_name(category)}" if category else ""
        return _sentence(f"acheté par {n_villagers} villageois{where}")
    if category:
        return _sentence(f"populaire au rayon {aisle_name(category)}")
    return _sentence("populaire sur l'île")


# --- N'oubliez pas… ---

def buy_again_reason(days_since_last: int, usual_interval: int) -> str:
    """Ex. « Vous en achetez environ toutes les semaines »."""
    if days_since_last >= usual_interval:
        return _sentence(f"dernier achat il y a {days_since_last} jours", f"d'habitude {_every(usual_interval)}")
    return _sentence(f"vous en achetez environ {_every(usual_interval)}")


# --- Produits similaires et remplacement ---

def price_difference(price: float, reference_price: float, tolerance: float = 0.05) -> str | None:
    """« moins cher » ou « plus cher » qu'un produit de référence (prix unitaires comparables)."""
    if not reference_price:
        return None
    gap = (price - reference_price) / reference_price
    if gap <= -tolerance:
        return "moins cher"
    if gap >= tolerance:
        return "plus cher"
    return None


def nutriscore_phrase(grade: str | None) -> str | None:
    """« Nutri-Score A » ; rien si le Nutri-Score est inconnu."""
    if not grade or not str(grade).strip():
        return None
    return f"Nutri-Score {str(grade).strip().upper()}"


def similar_reason(common: list[str], differences: list[str]) -> str:
    """Ex. « Même type de pain, moins cher, Nutri-Score A »."""
    return _sentence(*common, *[d for d in differences if d])


def replacement_reason(why: str) -> str:
    """Pourquoi on propose un remplaçant : produit en rupture ou contenant un allergène déclaré."""
    if why == "out_of_stock":
        return _sentence("pour remplacer un produit en rupture")
    if why == "allergen":
        return _sentence("sans les allergènes que vous avez déclarés")
    return _sentence("produit proche")


# --- Choisi pour vous et nouveau villageois ---

def for_you_reason(anchor_product_name: str) -> str:
    """Ex. « Les villageois qui achètent votre baguette achètent aussi ceci »."""
    return _sentence(f"les villageois qui achètent votre {anchor_product_name} achètent aussi ceci")


def cold_start_reason(favorite_category: str | None = None) -> str:
    """Ex. « Parce que vous aimez le rayon produits laitiers et œufs »."""
    if favorite_category:
        return _sentence(f"parce que vous aimez le rayon {aisle_name(favorite_category)}")
    return popular_reason()
