TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_menu",
            "description": "Gibt die Speisekarte des Restaurants zurück, optional gefiltert nach Kategorie.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Kategorie-Filter: 'pizza', 'pasta', 'getraenke' oder 'all' für alles",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_item_to_order",
            "description": "Fügt ein Gericht zur aktuellen Bestellung hinzu.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Name des Gerichts, wie auf der Speisekarte",
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Anzahl",
                    },
                    "notes": {
                        "type": "string",
                        "description": "Sonderwünsche, z.B. 'ohne Zwiebeln'",
                    },
                },
                "required": ["item_name", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remove_item_from_order",
            "description": "Entfernt ein Gericht aus der aktuellen Bestellung.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Name des Gerichts das entfernt werden soll",
                    },
                },
                "required": ["item_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_item_quantity",
            "description": "Ändert die Menge eines Gerichts in der Bestellung. Bei Menge 0 wird es entfernt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Name des Gerichts",
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Neue Menge (0 zum Entfernen)",
                    },
                },
                "required": ["item_name", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_order",
            "description": "Gibt die aktuelle Bestellung zurück (für Zusammenfassung).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_order",
            "description": "Bestellung abschliessen und ans Restaurant senden. Erst aufrufen wenn der Kunde bestätigt hat!",
            "parameters": {
                "type": "object",
                "properties": {
                    "delivery_type": {
                        "type": "string",
                        "enum": ["delivery", "pickup"],
                        "description": "'delivery' für Lieferung, 'pickup' für Abholung",
                    },
                    "address": {
                        "type": "string",
                        "description": "Lieferadresse (nur bei delivery)",
                    },
                },
                "required": ["delivery_type"],
            },
        },
    },
]
