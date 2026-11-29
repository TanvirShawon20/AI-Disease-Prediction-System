from pathlib import Path
import sys
from getpass import getpass

# Add project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db
from app.models import User, PredictionHistory, PredictionFeedback


def main():

    app = create_app("development")

    print("=" * 55)
    print("REAL FEEDBACK API TEST")
    print("=" * 55)

    with app.app_context():

        # 1. Get registered account credentials.
        email = input("\nEnter your registered email: ").strip()
        password = getpass("Enter your password: ")

        user = db.session.scalar(
            db.select(User).where(
                db.func.lower(User.email) == email.lower()
            )
        )

        if user is None or not user.is_active:
            print("\nERROR: Active user account not found.")
            return

        # 2. Select a prediction belonging to this user.
        try:
            prediction_id = int(
                input("Enter your prediction ID (e.g. 1): ").strip()
            )
        except ValueError:
            print("\nERROR: Prediction ID must be an integer.")
            return

        prediction = db.session.scalar(
            db.select(PredictionHistory).where(
                PredictionHistory.id == prediction_id,
                PredictionHistory.user_id == user.id
            )
        )

        if prediction is None:
            print("\nERROR: Prediction not found for this user.")
            return

        print("\nUSER VERIFIED:", user.username)
        print("PREDICTION VERIFIED:", prediction.predicted_disease)

        # 3. Login through JWT API.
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

        headers = {
            "Authorization": f"Bearer {token}"
        }

        print("JWT TOKEN GENERATED SUCCESSFULLY.")

        # 4. Submit feedback through the real API.
        feedback_response = client.post(
            f"/api/v1/feedback/{prediction_id}",
            json={
                "rating": 5,
                "comments": "Phase 5 real API integration test."
            },
            headers=headers
        )

        print("\nFEEDBACK STATUS:", feedback_response.status_code)
        print("FEEDBACK RESPONSE:", feedback_response.get_json())

        if feedback_response.status_code != 201:
            print("\nREAL FEEDBACK TEST FAILED.")
            return

        feedback_data = feedback_response.get_json()["feedback"]
        feedback_id = feedback_data["id"]

        # 5. Verify database persistence.
        db.session.expire_all()

        saved_feedback = db.session.get(
            PredictionFeedback,
            feedback_id
        )

        assert saved_feedback is not None
        assert saved_feedback.user_id == user.id
        assert saved_feedback.prediction_id == prediction.id
        assert saved_feedback.rating == 5

        print("\nDATABASE VERIFICATION:")
        print("Feedback ID:", saved_feedback.id)
        print("User ID:", saved_feedback.user_id)
        print("Prediction ID:", saved_feedback.prediction_id)
        print("Rating:", saved_feedback.rating)
        print("Comments:", saved_feedback.comments)

        print("\n" + "=" * 55)
        print("REAL FEEDBACK API TEST: SUCCESS")
        print("=" * 55)


if __name__ == "__main__":
    main()
