from pathlib import Path
import sys
from getpass import getpass

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db
from app.models import User, PredictionHistory


def main():

    app = create_app("development")

    print("=" * 60)
    print("REAL PDF PREDICTION REPORT TEST")
    print("=" * 60)

    with app.app_context():

        # 1. Authenticate the registered user.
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

        print("\nUSER VERIFIED:", user.username)

        # 2. Select an existing prediction.
        try:
            prediction_id = int(
                input("Enter prediction ID (e.g. 1): ").strip()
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

        print("JWT AUTHENTICATION: SUCCESS")

        # 4. Request the PDF report.
        response = client.get(
            f"/api/v1/report/{prediction_id}/pdf",
            headers=headers
        )

        print("\nPDF RESPONSE STATUS:", response.status_code)
        print("CONTENT TYPE:", response.content_type)
        print(
            "CONTENT DISPOSITION:",
            response.headers.get("Content-Disposition")
        )

        if response.status_code != 200:
            print("\nPDF GENERATION FAILED.")
            try:
                print("ERROR:", response.get_json())
            except Exception:
                print(response.get_data(as_text=True)[:1000])
            return

        # 5. Verify PDF response.
        if response.mimetype != "application/pdf":
            print("\nERROR: Response is not a PDF.")
            return

        if not response.data.startswith(b"%PDF-"):
            print("\nERROR: Invalid PDF file signature.")
            return

        # 6. Save generated PDF locally.
        output_directory = PROJECT_ROOT / "generated_reports"
        output_directory.mkdir(parents=True, exist_ok=True)

        output_file = (
            output_directory /
            f"prediction-report-{prediction_id}.pdf"
        )

        output_file.write_bytes(response.data)

        print("\nPDF VERIFICATION:")
        print("File:", output_file)
        print("File size:", len(response.data), "bytes")
        print("PDF signature: Valid")

        assert output_file.exists()
        assert output_file.stat().st_size > 0

        print("\n" + "=" * 60)
        print("REAL PDF REPORT TEST: SUCCESS")
        print("=" * 60)


if __name__ == "__main__":
    main()
