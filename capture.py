import json
import os
from datetime import datetime, timedelta, timezone
import requests

EAT = timezone(timedelta(hours=3))
ARCHIVE_FILE = "archives_betpawa.json"
MAX_MATCHES = 50


def load_existing_archive():
    if not os.path.exists(ARCHIVE_FILE):
        return []
    try:
        with open(ARCHIVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def fetch_matches_for_today(date_str, api_key):
    if not api_key:
        print("Aucune cle ODDS_API_KEY configuree : aucune nouvelle requete externe effectuee.")
        return []

    url = "https://api.oddspapi.io/v4/fixtures"
    params = {"apiKey": api_key, "date": date_str}

    try:
        resp = requests.get(url, params=params, timeout=25)
        resp.raise_for_status()
        payload = resp.json()
        fixtures = payload.get("fixtures", [])[:MAX_MATCHES]
    except Exception as exc:
        print(f"Erreur lors de la recuperation des matchs : {exc}")
        return []

    captured = []
    for fx in fixtures:
        fixture_id = fx.get("id") or fx.get("fixtureId")
        odds_str = "En attente / Base betpawa"

        if fixture_id:
            try:
                odds_resp = requests.get(
                    "https://api.oddspapi.io/v4/odds",
                    params={
                        "apiKey": api_key,
                        "fixtureId": fixture_id,
                        "bookmakers": "betpawa",
                    },
                    timeout=20,
                )
                if odds_resp.status_code == 200:
                    odds_json = odds_resp.json()
                    if isinstance(odds_json, dict) and odds_json:
                        odds_str = str(odds_json.get("summary") or odds_str)
            except Exception:
                pass

        captured.append({
            "date": date_str,
            "captured_at": datetime.now(EAT).strftime("%Y-%m-%d %H:%M:%S EAT"),
            "kickoff": fx.get("startTime", "12:00 EAT"),
            "league": fx.get("tournamentName", "Football"),
            "teamA": fx.get("participant1Name", "Equipe A"),
            "teamB": fx.get("participant2Name", "Equipe B"),
            "bookmaker": "betpawa",
            "odds": odds_str,
            "scoreA": fx.get("homeScore"),
            "scoreB": fx.get("awayScore"),
        })

    return captured


def main():
    now_eat = datetime.now(EAT)
    today_str = now_eat.strftime("%Y-%m-%d")
    api_key = os.environ.get("ODDS_API_KEY", "").strip()

    archive = load_existing_archive()
    existing_keys = {
        f"{item.get('date')}_{item.get('teamA')}_{item.get('teamB')}"
        for item in archive
    }

    new_matches = fetch_matches_for_today(today_str, api_key)
    added_count = 0

    for match in new_matches:
        key = f"{match['date']}_{match['teamA']}_{match['teamB']}"
        if key not in existing_keys:
            archive.append(match)
            existing_keys.add(key)
            added_count += 1

    with open(ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

    print(f"Termine ({today_str} 00h00 EAT) : {added_count} nouvelle(s) rencontre(s) ajoutee(s), total archive = {len(archive)}.")


if __name__ == "__main__":
    main()
          
