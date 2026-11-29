"""Safely seed the DiseaseInfo catalogue from the project JSON file.

Default mode is a dry run. Use --apply to insert/update the catalogue.
The script validates every seed label against the trained model classes,
including whitespace and spelling, before it writes anything.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import DiseaseInfo  # noqa: E402
from app.ml.predictor import load_model  # noqa: E402


SEED_FILE = PROJECT_ROOT / "data" / "seed" / "disease_info_seed.json"


def load_and_validate_seed() -> list[dict]:
    if not SEED_FILE.is_file():
        raise FileNotFoundError(f"Seed file not found: {SEED_FILE}")

    with SEED_FILE.open("r", encoding="utf-8") as file:
        entries = json.load(file)

    if not isinstance(entries, list):
        raise ValueError("The disease seed file must contain a JSON list.")

    required_fields = {"name", "description", "precautions", "source"}
    names = []

    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Entry {index} must be a JSON object.")

        missing = required_fields - set(entry)
        if missing:
            raise ValueError(f"Entry {index} is missing fields: {sorted(missing)}")

        # Deliberately do not strip name: spaces/case/spelling must match the model.
        if not isinstance(entry["name"], str) or entry["name"] == "":
            raise ValueError(f"Entry {index} has an invalid disease name.")
        if not isinstance(entry["description"], str) or not entry["description"].strip():
            raise ValueError(f"Entry {index} has an empty description.")
        if not isinstance(entry["precautions"], list) or not all(
            isinstance(item, str) and item.strip() for item in entry["precautions"]
        ):
            raise ValueError(f"Entry {index} precautions must be a list of non-empty strings.")
        if not isinstance(entry["source"], str) or not entry["source"].startswith("https://"):
            raise ValueError(f"Entry {index} must have an HTTPS source URL.")
        if len(entry["source"]) > 500:
            raise ValueError(f"Entry {index} source exceeds the database limit of 500 characters.")

        names.append(entry["name"])

    if len(names) != len(set(names)):
        raise ValueError("The seed file contains duplicate disease names.")

    model = load_model()
    estimator = model.named_steps.get("model")
    if estimator is None or not hasattr(estimator, "classes_"):
        raise ValueError("The trained pipeline does not expose model classes_.")

    model_names = {str(name) for name in estimator.classes_}
    seed_names = set(names)

    missing_from_seed = sorted(model_names - seed_names)
    extra_in_seed = sorted(seed_names - model_names)

    if missing_from_seed or extra_in_seed:
        details = []
        if missing_from_seed:
            details.append(f"Missing model labels: {missing_from_seed}")
        if extra_in_seed:
            details.append(f"Names not present in model: {extra_in_seed}")
        raise ValueError(
            "Disease seed labels do not exactly match the trained model. "
            + " | ".join(details)
        )

    if len(names) != 41:
        raise ValueError(
            f"Expected 41 disease records for this model, found {len(names)}."
        )

    return entries


def run_seed(apply_changes: bool) -> None:
    entries = load_and_validate_seed()
    app = create_app("development")

    with app.app_context():
        existing_by_name = {
            record.name: record
            for record in db.session.scalars(db.select(DiseaseInfo)).all()
        }

        to_insert = [entry for entry in entries if entry["name"] not in existing_by_name]
        to_update = [entry for entry in entries if entry["name"] in existing_by_name]

        print("=" * 65)
        print("DISEASE INFORMATION CATALOGUE SEED")
        print("=" * 65)
        print(f"Seed file: {SEED_FILE}")
        print(f"Model labels verified: {len(entries)}")
        print(f"Records to insert: {len(to_insert)}")
        print(f"Existing records to check/update: {len(to_update)}")
        print(f"Existing catalogue records: {len(existing_by_name)}")

        if not apply_changes:
            print("\nDRY RUN ONLY: no database changes were made.")
            print("Review the source URLs and content, then run with --apply to write.")
            return

        now = datetime.now(timezone.utc)
        inserted = 0
        updated = 0
        unchanged = 0

        try:
            for entry in entries:
                record = existing_by_name.get(entry["name"])

                if record is None:
                    record = DiseaseInfo(name=entry["name"])
                    db.session.add(record)
                    inserted += 1
                else:
                    current_values = (
                        record.description,
                        record.precautions,
                        record.source,
                    )
                    new_values = (
                        entry["description"],
                        entry["precautions"],
                        entry["source"],
                    )
                    if current_values == new_values:
                        unchanged += 1
                        continue
                    updated += 1

                record.description = entry["description"]
                record.precautions = entry["precautions"]
                record.source = entry["source"]
                record.updated_at = now

            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        print("\nDATABASE UPDATE SUCCESSFUL")
        print(f"Inserted: {inserted}")
        print(f"Updated: {updated}")
        print(f"Unchanged: {unchanged}")
        print(f"Catalogue records now: {db.session.scalar(db.select(db.func.count()).select_from(DiseaseInfo))}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate and seed the 41 disease information records."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply inserts/updates. Without this flag, the script only previews changes.",
    )
    args = parser.parse_args()

    run_seed(apply_changes=args.apply)


if __name__ == "__main__":
    main()
