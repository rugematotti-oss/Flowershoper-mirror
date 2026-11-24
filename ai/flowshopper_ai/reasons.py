# Phrases d'explication courtes, réutilisées par toutes les fonctions (P1)


def usual_reason(times_bought: int, last_orders: int) -> str:
    """Ex. « Dans 8 de vos 10 dernières commandes »."""
    raise NotImplementedError


def popular_reason(category: str | None = None) -> str:
    """Ex. « Populaire sur l'île » ou « Populaire en boulangerie »."""
    raise NotImplementedError


def buy_again_reason(days_since_last: int, usual_interval: int) -> str:
    """Ex. « Vous en achetez environ toutes les semaines »."""
    raise NotImplementedError


def similar_reason(common: list[str], differences: list[str]) -> str:
    """Ex. « Même type de pain, moins cher, Nutri-Score A »."""
    raise NotImplementedError


def for_you_reason(anchor_product_name: str) -> str:
    """Ex. « Les villageois qui achètent votre baguette achètent aussi ceci »."""
    raise NotImplementedError


def cold_start_reason(favorite_category: str | None = None) -> str:
    """Ex. « Parce que vous aimez les produits laitiers »."""
    raise NotImplementedError
