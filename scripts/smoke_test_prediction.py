from pathlib import Path
import sys
from getpass import getpass

# Add the project root to Python's module search path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Application imports
from app import create_app
from app.extensions import db
from app.models import User, PredictionHistory


SAMPLE_SYMPTOMS = {
    "Symptom_1": "itching",
    "Symptom_2": "skin_rash",
    "Symptom_3": "nodal_skin_eruptions"
}


def main():

    app = create_app("development")

    print("=" * 55)
    print("REAL ML PREDICTION API TEST")
    print("=" * 55)

    email = input("\nEnter your registered email: ").strip()
    password = getpass("Enter your password: ")

    with app.app_context():

        user = db.session.scalar(
            db.select(User).where(
                db.func.lower(User.email) == email.lower()
            )
        )

        if user is None:
            print("\nERROR: User account not found.")
            return

        if not user.is_active:
            print("\nERROR: User account is inactive.")
            return

        print("\nUSER VERIFIED:", user.username)

        client = app.test_client()

        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password
            }
        )

        print("\nLOGIN STATUS:", login_response.status_code)

        if login_response.status_code != 200:
            print("LOGIN RESPONSE:", login_response.get_json())
            return

        token = login_response.get_json()["access_token"]

        print("JWT TOKEN GENERATED SUCCESSFULLY.")

        headers = {
            "Authorization": f"Bearer {token}"
        }

        prediction_response = client.post(
            "/api/v1/predict",
            json={
                "symptoms": SAMPLE_SYMPTOMS
            },
            headers=headers
        )

        print("\nPREDICTION STATUS:", prediction_response.status_code)

        result = prediction_response.get_json()

        print("\nPREDICTION RESPONSE:")
        print(result)

        if prediction_response.status_code != 200:
            print("\nREAL PREDICTION TEST FAILED.")
            return

        prediction_id = result["prediction_id"]
        prediction = result["prediction"]

        print("\nPREDICTED DISEASE:", prediction["disease"])
        print("CONFIDENCE:", prediction["confidence"])
        print("CONFIDENT:", prediction["is_confident"])

        print("\nTOP 3 PREDICTIONS:")

        for item in prediction["top_3"]:
            print(
                f'{item["rank"]}. {item["disease"]} '
                f'({item["probability"]:.2%})'
            )

        history = db.session.get(
            PredictionHistory,
            prediction_id
        )

        if history is None:
            print("\nERROR: Prediction was not saved.")
            return

        print("\nDATABASE VERIFICATION:")

        print("Prediction ID:", history.id)
        print("User ID:", history.user_id)
        print("Predicted Disease:", history.predicted_disease)

        assert history.user_id == user.id
        assert history.predicted_disease == prediction["disease"]

        print("\n" + "=" * 55)
        print("REAL ML PREDICTION TEST: SUCCESS")
        print("=" * 55)


if __name__ == "__main__":
    main()
