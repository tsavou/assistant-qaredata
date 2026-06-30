"""
LangGraph tools – high-level Python functions that the Gemini agent can call
to query the QareData MongoDB database.

Each tool is decorated with @tool so LangGraph can automatically generate
the function-calling schema for the LLM.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from bson import ObjectId
from langchain_core.tools import tool

from database import Database

# ── Helpers ──────────────────────────────────────────────────────────────────

FREQUENCY_DAYS: dict[str, int] = {
    "daily": 1,
    "weekly": 7,
    "biweekly": 14,
    "monthly": 30,
    "quarterly": 91,
    "trimestriel": 91,
    "semiannual": 182,
    "semestriel": 182,
    "yearly": 365,
    "annuel": 365,
}

FREQUENCY_LABELS: dict[str, str] = {
    "daily": "Quotidien",
    "weekly": "Hebdomadaire",
    "biweekly": "Bi-mensuel",
    "monthly": "Mensuel",
    "quarterly": "Trimestriel",
    "trimestriel": "Trimestriel",
    "semiannual": "Semestriel",
    "semestriel": "Semestriel",
    "yearly": "Annuel",
    "annuel": "Annuel",
    "other": "Autre / Sur événement",
}


def _serialize(obj):
    """Make a MongoDB document JSON-serialisable."""
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(i) for i in obj]
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj


def _prop_value(properties: list[dict], data_name: str) -> str | None:
    """Extract a property value by its dataName from an asset's properties array."""
    for p in properties:
        if p.get("dataName", "").lower() == data_name.lower():
            return p.get("value")
    return None


# ── Tools ────────────────────────────────────────────────────────────────────

@tool
def list_buildings() -> str:
    """Liste toutes les copropriétés / bâtiments / sites disponibles dans la base de données, avec leurs adresses.
    Utilise cet outil lorsque l'utilisateur veut connaître les sites gérés ou cherche un nom de bâtiment."""
    db = Database.get_db()
    datasets = db["datasets"].find({"name": {"$regex": "copropri", "$options": "i"}})
    results = []
    for ds in datasets:
        owner_name = ds.get("owner", {}).get("name", "Inconnu") if isinstance(ds.get("owner"), dict) else "Inconnu"
        for entry in ds.get("data", []):
            props = entry.get("properties", {})
            results.append({
                "nom": entry.get("value"),
                "adresse": props.get("Adresse", "N/A"),
                "ville": props.get("Ville", "N/A"),
                "code_postal": props.get("Code Postal", "N/A"),
                "gestionnaire": owner_name,
            })
    if not results:
        return "Aucune copropriété trouvée dans la base de données."
    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def get_equipment_for_building(
    building_name: str,
    equipment_type: Optional[str] = None,
) -> str:
    """Récupère tous les équipements (assets) rattachés à un bâtiment / copropriété.
    Peut filtrer par type d'équipement.

    Args:
        building_name: Nom du bâtiment ou de la copropriété (ex: BLANCHEMAILLE, RESIDENCE SATURNE).
        equipment_type: Filtre optionnel sur le type d'équipement (ex: incendie, ascenseur, chauffage).
    """
    db = Database.get_db()
    query: dict = {
        "properties": {
            "$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}
        }
    }
    if equipment_type:
        query["type.name"] = {"$regex": equipment_type, "$options": "i"}

    assets = list(db["assets"].find(query))
    if not assets:
        msg = f"Aucun équipement trouvé pour « {building_name} »"
        if equipment_type:
            msg += f" de type « {equipment_type} »"
        return msg

    results = []
    for asset in assets:
        props = asset.get("properties", [])
        maintenance = asset.get("maintenance", [])
        loc = asset.get("location", {})

        results.append({
            "identifiant": asset.get("shortUid"),
            "type_equipement": asset.get("type", {}).get("name", "Inconnu"),
            "nom": _prop_value(props, "Nom / Identifiant") or "N/A",
            "copropriete": _prop_value(props, "Copropriétés") or "N/A",
            "prestataire": _prop_value(props, "Prestataires") or "N/A",
            "proprietes": {
                p.get("label", p.get("dataName", "?")): p.get("value", "")
                for p in props
                if p.get("dataName") not in ("Copropriétés", "Prestataires", "Nom / Identifiant")
            },
            "plan_maintenance": [
                {
                    "nom": m.get("name"),
                    "frequence": FREQUENCY_LABELS.get(m.get("frequency", "").lower(), m.get("frequency", "?")),
                    "description": m.get("description", ""),
                }
                for m in maintenance
            ],
            "localisation": {
                "adresse": loc.get("address", "N/A"),
                "etage": loc.get("floor", "N/A"),
                "emplacement": loc.get("placement", "N/A"),
            },
        })

    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def get_interventions(
    building_name: Optional[str] = None,
    asset_short_uid: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 30,
) -> str:
    """Récupère l'historique des interventions (maintenance réalisée).
    Peut filtrer par bâtiment, par identifiant d'équipement, ou par statut.

    Args:
        building_name: Nom du bâtiment (optionnel).
        asset_short_uid: Identifiant court (shortUid) d'un équipement précis (optionnel).
        status: Filtre par statut (ex: done, pending) (optionnel).
        limit: Nombre maximum d'interventions retournées (défaut 30).
    """
    db = Database.get_db()

    # Resolve asset IDs
    if asset_short_uid:
        asset_ids = [asset_short_uid]
    elif building_name:
        cursor = db["assets"].find(
            {"properties": {"$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}}},
            {"shortUid": 1},
        )
        asset_ids = [a["shortUid"] for a in cursor]
        if not asset_ids:
            return f"Aucun équipement trouvé pour « {building_name} », donc aucune intervention."
    else:
        asset_ids = None

    query: dict = {}
    if asset_ids is not None:
        query["assetId"] = {"$in": asset_ids}
    if status:
        query["status"] = {"$regex": status, "$options": "i"}

    interventions = list(db["interventions"].find(query).sort("date", -1).limit(limit))
    if not interventions:
        return "Aucune intervention trouvée pour ces critères."

    results = []
    for intv in interventions:
        results.append({
            "equipement_id": intv.get("assetId"),
            "date": intv["date"].isoformat() if intv.get("date") else "N/A",
            "type_intervention": intv.get("label", "N/A"),
            "description": intv.get("description", ""),
            "statut": intv.get("status", "N/A"),
            "technicien": f"{intv.get('firstName', '')} {intv.get('lastName', '')}".strip() or "N/A",
            "email_technicien": intv.get("email", "N/A"),
            "localisation": {
                "adresse": intv.get("location", {}).get("address", "N/A"),
                "ville": intv.get("location", {}).get("city", "N/A"),
            },
            "notes": intv.get("notes", ""),
        })

    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def check_overdue_maintenance(building_name: Optional[str] = None) -> str:
    """Vérifie les maintenances en retard.
    Peut vérifier un bâtiment donné ou l'ensemble du portefeuille si aucun bâtiment n'est précisé.
    IMPORTANT : utilise cet outil quand l'utilisateur demande s'il y a des retards ou des maintenances en retard.

    Args:
        building_name: Nom du bâtiment (ex: BLANCHEMAILLE). Laisser vide pour tout le portefeuille.
    """
    db = Database.get_db()
    now = datetime.utcnow()

    query = {"maintenance": {"$exists": True, "$ne": []}}
    if building_name:
        query["properties"] = {"$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}}

    assets = list(db["assets"].find(query))

    if not assets:
        return f"Aucun équipement avec plan de maintenance trouvé."

    results: list[dict] = []
    for asset in assets:
        asset_name = _prop_value(asset.get("properties", []), "Nom / Identifiant") or "N/A"
        asset_type = asset.get("type", {}).get("name", "Inconnu")
        short_uid = asset.get("shortUid", "?")

        # All interventions for this asset, newest first
        interventions = list(
            db["interventions"].find({"assetId": short_uid}).sort("date", -1)
        )

        for maint in asset.get("maintenance", []):
            maint_name = maint.get("name", "?")
            freq_key = maint.get("frequency", "").lower()
            freq_days = FREQUENCY_DAYS.get(freq_key)

            if freq_days is None:
                results.append({
                    "equipement": asset_name,
                    "equipement_id": short_uid,
                    "type": asset_type,
                    "maintenance": maint_name,
                    "frequence": FREQUENCY_LABELS.get(freq_key, freq_key),
                    "statut": "⚠️ INDÉTERMINÉ",
                    "raison": f"Fréquence « {freq_key} » non planifiable automatiquement (sur événement).",
                })
                continue

            # Find the most recent intervention whose label matches this maintenance
            last_matching = None
            for intv in interventions:
                label = (intv.get("label") or "").lower()
                if maint_name.lower() in label or label in maint_name.lower():
                    last_matching = intv
                    break

            # Fallback: use the very last intervention if no label match
            if last_matching is None and interventions:
                last_matching = interventions[0]

            if last_matching and last_matching.get("date"):
                days_since = (now - last_matching["date"]).days
                is_overdue = days_since > freq_days
                results.append({
                    "equipement": asset_name,
                    "equipement_id": short_uid,
                    "type": asset_type,
                    "maintenance": maint_name,
                    "frequence": FREQUENCY_LABELS.get(freq_key, freq_key),
                    "derniere_intervention": last_matching["date"].isoformat(),
                    "jours_depuis": days_since,
                    "delai_attendu_jours": freq_days,
                    "statut": "🔴 EN RETARD" if is_overdue else "🟢 À jour",
                    "retard_jours": max(0, days_since - freq_days),
                })
            else:
                # No intervention at all
                created = asset.get("claimedAt") or asset.get("createdAt")
                days_since = (now - created).days if created else None
                results.append({
                    "equipement": asset_name,
                    "equipement_id": short_uid,
                    "type": asset_type,
                    "maintenance": maint_name,
                    "frequence": FREQUENCY_LABELS.get(freq_key, freq_key),
                    "derniere_intervention": None,
                    "statut": "🔴 EN RETARD – Aucune intervention enregistrée",
                    "jours_depuis_creation": days_since,
                })

    if not results:
        return f"Aucun plan de maintenance trouvé pour les équipements de « {building_name} »."

    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def get_service_providers(
    building_name: Optional[str] = None,
    equipment_type: Optional[str] = None,
) -> str:
    """Récupère les prestataires de maintenance associés aux équipements.
    Peut filtrer par bâtiment et/ou par type d'équipement.

    Args:
        building_name: Nom du bâtiment (optionnel).
        equipment_type: Type d'équipement (optionnel, ex: ascenseur, incendie).
    """
    db = Database.get_db()
    query: dict = {}
    if building_name:
        query["properties"] = {
            "$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}
        }
    if equipment_type:
        query["type.name"] = {"$regex": equipment_type, "$options": "i"}

    assets = list(db["assets"].find(query))
    results = []
    seen = set()
    for asset in assets:
        props = asset.get("properties", [])
        prestataire = _prop_value(props, "Prestataires")
        building = _prop_value(props, "Copropriétés")
        asset_name = _prop_value(props, "Nom / Identifiant")

        if prestataire:
            key = (building, asset.get("type", {}).get("name"), prestataire)
            if key not in seen:
                seen.add(key)
                results.append({
                    "copropriete": building or "N/A",
                    "equipement": asset_name or "N/A",
                    "type_equipement": asset.get("type", {}).get("name", "Inconnu"),
                    "equipement_id": asset.get("shortUid"),
                    "prestataire": prestataire,
                })

    if not results:
        return "Aucun prestataire trouvé pour les critères spécifiés."
    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def get_maintenance_summary(building_name: str) -> str:
    """Génère un résumé complet de l'état de maintenance d'un bâtiment.
    Inclut : nombre d'équipements, interventions récentes, maintenances en retard, prestataires.
    Utilise cet outil quand l'utilisateur demande un résumé ou un état des lieux général.

    Args:
        building_name: Nom du bâtiment (ex: BLANCHEMAILLE).
    """
    db = Database.get_db()
    now = datetime.utcnow()

    # Équipements
    assets = list(db["assets"].find({
        "properties": {"$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}}
    }))
    if not assets:
        return f"Aucun équipement trouvé pour « {building_name} »."

    asset_uids = [a["shortUid"] for a in assets]

    # Interventions
    all_interventions = list(
        db["interventions"].find({"assetId": {"$in": asset_uids}}).sort("date", -1)
    )

    # Stats
    type_counts: dict[str, int] = {}
    prestataires: set[str] = set()
    for asset in assets:
        t = asset.get("type", {}).get("name", "Inconnu")
        type_counts[t] = type_counts.get(t, 0) + 1
        prest = _prop_value(asset.get("properties", []), "Prestataires")
        if prest:
            prestataires.add(prest)

    recent_30d = [
        i for i in all_interventions
        if i.get("date") and (now - i["date"]).days <= 30
    ]

    # Overdue count
    overdue_count = 0
    assets_with_plan = [a for a in assets if a.get("maintenance")]
    for asset in assets_with_plan:
        for maint in asset.get("maintenance", []):
            freq_days = FREQUENCY_DAYS.get(maint.get("frequency", "").lower())
            if freq_days is None:
                continue
            asset_intvs = [i for i in all_interventions if i.get("assetId") == asset["shortUid"]]
            if asset_intvs:
                last = asset_intvs[0]
                if last.get("date") and (now - last["date"]).days > freq_days:
                    overdue_count += 1
            else:
                created = asset.get("claimedAt") or asset.get("createdAt")
                if created and (now - created).days > freq_days:
                    overdue_count += 1

    summary = {
        "batiment": building_name,
        "nombre_equipements": len(assets),
        "equipements_par_type": type_counts,
        "nombre_total_interventions": len(all_interventions),
        "interventions_30_derniers_jours": len(recent_30d),
        "equipements_avec_plan_maintenance": len(assets_with_plan),
        "maintenances_en_retard": overdue_count,
        "prestataires": sorted(prestataires),
        "derniere_intervention": {
            "date": all_interventions[0]["date"].isoformat(),
            "type": all_interventions[0].get("label", "N/A"),
            "technicien": f"{all_interventions[0].get('firstName', '')} {all_interventions[0].get('lastName', '')}".strip(),
        } if all_interventions else None,
    }

@tool
def find_equipment_without_recent_intervention(days: int, building_name: Optional[str] = None) -> str:
    """Trouve les équipements qui n'ont pas eu d'intervention depuis un nombre de jours donné.
    Utile pour les requêtes du type "Quels équipements n'ont pas été entretenus depuis 6 semaines".

    Args:
        days: Le nombre de jours (ex: 42 pour 6 semaines).
        building_name: Nom du bâtiment (optionnel).
    """
    db = Database.get_db()
    now = datetime.utcnow()

    query = {}
    if building_name:
        query["properties"] = {"$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}}

    assets = list(db["assets"].find(query))
    if not assets:
        return "Aucun équipement trouvé."

    asset_uids = [a["shortUid"] for a in assets]
    
    # Get the latest intervention for each asset
    pipeline = [
        {"$match": {"assetId": {"$in": asset_uids}}},
        {"$sort": {"date": -1}},
        {"$group": {"_id": "$assetId", "last_date": {"$first": "$date"}}}
    ]
    last_interventions = {doc["_id"]: doc["last_date"] for doc in db["interventions"].aggregate(pipeline)}

    results = []
    for asset in assets:
        short_uid = asset.get("shortUid")
        asset_name = _prop_value(asset.get("properties", []), "Nom / Identifiant") or "N/A"
        building = _prop_value(asset.get("properties", []), "Copropriétés") or "N/A"
        last_date = last_interventions.get(short_uid)

        if last_date:
            days_since = (now - last_date).days
            if days_since >= days:
                results.append({
                    "equipement": asset_name,
                    "copropriete": building,
                    "derniere_intervention": last_date.isoformat(),
                    "jours_sans_intervention": days_since
                })
        else:
            # No intervention ever
            created = asset.get("claimedAt") or asset.get("createdAt")
            days_since = (now - created).days if created else None
            if days_since is None or days_since >= days:
                results.append({
                    "equipement": asset_name,
                    "copropriete": building,
                    "derniere_intervention": "Jamais",
                    "jours_sans_intervention": days_since or "N/A"
                })

    if not results:
        return f"Aucun équipement sans intervention depuis plus de {days} jours."
    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def get_upcoming_interventions(days_ahead: int = 7, building_name: Optional[str] = None) -> str:
    """Liste les interventions prévues (échéances à venir) dans les X prochains jours.
    Utile pour répondre à "Quelles sont les interventions prévues cette semaine ?".

    Args:
        days_ahead: Nombre de jours à anticiper (défaut: 7 pour une semaine).
        building_name: Nom du bâtiment (optionnel).
    """
    db = Database.get_db()
    now = datetime.utcnow()

    query = {"maintenance": {"$exists": True, "$ne": []}}
    if building_name:
        query["properties"] = {"$elemMatch": {"value": {"$regex": building_name, "$options": "i"}}}

    assets = list(db["assets"].find(query))
    results = []

    for asset in assets:
        short_uid = asset.get("shortUid", "?")
        asset_name = _prop_value(asset.get("properties", []), "Nom / Identifiant") or "N/A"
        building = _prop_value(asset.get("properties", []), "Copropriétés") or "N/A"
        
        interventions = list(db["interventions"].find({"assetId": short_uid}).sort("date", -1))
        
        for maint in asset.get("maintenance", []):
            freq_key = maint.get("frequency", "").lower()
            freq_days = FREQUENCY_DAYS.get(freq_key)
            if not freq_days:
                continue
                
            maint_name = maint.get("name", "?")
            last_matching = None
            for intv in interventions:
                label = (intv.get("label") or "").lower()
                if maint_name.lower() in label or label in maint_name.lower():
                    last_matching = intv
                    break
            
            if not last_matching and interventions:
                last_matching = interventions[0]

            if last_matching and last_matching.get("date"):
                # Due date = last date + freq_days
                days_since = (now - last_matching["date"]).days
                days_until_due = freq_days - days_since
                
                # If it's due in the next `days_ahead` days (and not already overdue)
                # Wait, if it's overdue, it's also "upcoming/action needed". We can include 
                # things due between -infinity and days_ahead, but specifically focus on upcoming.
                if 0 <= days_until_due <= days_ahead:
                    results.append({
                        "equipement": asset_name,
                        "copropriete": building,
                        "maintenance_prevue": maint_name,
                        "frequence": FREQUENCY_LABELS.get(freq_key, freq_key),
                        "jours_avant_echeance": days_until_due
                    })
            else:
                # No intervention, it's overdue, but could be listed if needed. We'll skip or list it as due now.
                pass

    if not results:
        return f"Aucune intervention prévue dans les {days_ahead} prochains jours."
    return json.dumps(results, ensure_ascii=False, indent=2)


# ── Collect all tools for the agent ──────────────────────────────────────────

ALL_TOOLS = [
    list_buildings,
    get_equipment_for_building,
    get_interventions,
    check_overdue_maintenance,
    get_service_providers,
    get_maintenance_summary,
    find_equipment_without_recent_intervention,
    get_upcoming_interventions,
]
