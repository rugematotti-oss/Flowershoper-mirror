# Réponses fixes renvoyées par le mock, au format de contract/openapi.yaml

# Produits recommandés pour chaque fonction, avec leur raison
FIXTURES = {
    "popular": [
        {"product_id": "FS-0001", "score": 0.98, "reason": "Populaire sur l'île"},
        {"product_id": "FS-0031", "score": 0.91, "reason": "Populaire sur l'île"},
        {"product_id": "FS-0028", "score": 0.87, "reason": "Populaire sur l'île"},
        {"product_id": "FS-0040", "score": 0.80, "reason": "Populaire en produits laitiers"},
        {"product_id": "FS-0037", "score": 0.76, "reason": "Populaire en produits laitiers"},
    ],
    "usual": [
        {"product_id": "FS-0013", "score": 0.95, "reason": "Dans 8 de vos 10 dernières commandes"},
        {"product_id": "FS-0034", "score": 0.82, "reason": "Dans 6 de vos 10 dernières commandes"},
        {"product_id": "FS-0040", "score": 0.64, "reason": "Dans 5 de vos 10 dernières commandes"},
    ],
    "buy-again": [
        {"product_id": "FS-0034", "score": 0.88, "reason": "Vous en achetez environ toutes les semaines"},
        {"product_id": "FS-0013", "score": 0.73, "reason": "Votre dernier achat date de 9 jours"},
    ],
    "similar": [
        {"product_id": "FS-0013", "score": 0.93, "reason": "Même type de pain, moins cher"},
        {"product_id": "FS-0028", "score": 0.71, "reason": "Pain du quotidien, Nutri-Score C"},
        {"product_id": "FS-0007", "score": 0.65, "reason": "Pain sans gluten"},
    ],
    "for-you": [
        {"product_id": "FS-0022", "score": 0.77, "reason": "Les villageois qui achètent votre baguette achètent aussi ceci"},
        {"product_id": "FS-0016", "score": 0.69, "reason": "Les villageois qui achètent vos œufs achètent aussi ceci"},
        {"product_id": "FS-0004", "score": 0.58, "reason": "Les villageois qui achètent votre beurre achètent aussi ceci"},
    ],
    "cold-start": [
        {"product_id": "FS-0001", "score": 0.90, "reason": "Populaire sur l'île"},
        {"product_id": "FS-0037", "score": 0.84, "reason": "Parce que vous aimez les produits laitiers"},
        {"product_id": "FS-0031", "score": 0.79, "reason": "Parce que vous aimez les produits laitiers"},
    ],
}

# Messages des erreurs simulables avec ?simulate_error=CODE
ERRORS = {
    "UNKNOWN_VILLAGER": (404, "Ce villageois est inconnu du service de recommandation"),
    "UNKNOWN_PRODUCT": (404, "Ce produit est inconnu du catalogue"),
    "NOT_ENOUGH_HISTORY": (409, "Pas assez de commandes pour cette fonction"),
    "MODEL_NOT_LOADED": (503, "Les modèles ne sont pas encore chargés"),
}
