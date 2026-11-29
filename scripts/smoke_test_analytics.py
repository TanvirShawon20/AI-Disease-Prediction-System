from pathlib import Path
import sys
from getpass import getpass

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app


def main():

    app = create_app("development")

    print("=" * 60)
    print("REAL ANALYTICS API TEST")
    print("=" * 60)

    email = input("\nEnter your registered email: ").strip()
    password = getpass("Enter your password: ")

    with app.app_context():

        client = app.test_client()

        # 1. Authenticate using JWT.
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

        # 2. Test analytics summary.
        print("\n" + "-" * 60)
        print("1. ANALYTICS SUMMARY")
        print("-" * 60)

        summary_response = client.get(
            "/api/v1/analytics/summary",
            headers=headers
        )

        print("STATUS:", summary_response.status_code)

        summary_data = summary_response.get_json()

        print("RESPONSE:", summary_data)

        if summary_response.status_code != 200:
            print("SUMMARY TEST FAILED.")
            return

        summary = summary_data["summary"]

        assert summary["total_predictions"] >= 1
        assert summary["total_feedback"] >= 1
        assert summary["average_confidence"] is not None
        assert summary["average_rating"] is not None

        print("\nTOTAL PREDICTIONS:", summary["total_predictions"])
        print("AVERAGE CONFIDENCE:", summary["average_confidence"])
        print("TOTAL FEEDBACK:", summary["total_feedback"])
        print("AVERAGE RATING:", summary["average_rating"])

        # 3. Test prediction trends.
        print("\n" + "-" * 60)
        print("2. PREDICTION TRENDS")
        print("-" * 60)

        trends_response = client.get(
            "/api/v1/analytics/trends?days=7",
            headers=headers
        )

        print("STATUS:", trends_response.status_code)

        trends_data = trends_response.get_json()

        print("RESPONSE:", trends_data)

        if trends_response.status_code != 200:
            print("TRENDS TEST FAILED.")
            return

        trends = trends_data["trends"]

        assert trends["days"] == 7
        assert len(trends["items"]) == 7

        print("\nDATE RANGE:", trends["start_date"], "to", trends["end_date"])
        print("TOTAL PREDICTIONS IN RANGE:", trends["total_predictions"])

        for item in trends["items"]:
            print(
                item["date"],
                "| Count:", item["prediction_count"],
                "| Average confidence:", item["average_confidence"]
            )

        # 4. Test model analytics.
        print("\n" + "-" * 60)
        print("3. MODEL ANALYTICS")
        print("-" * 60)

        model_response = client.get(
            "/api/v1/analytics/models",
            headers=headers
        )

        print("STATUS:", model_response.status_code)

        model_data = model_response.get_json()

        print("RESPONSE:", model_data)

        if model_response.status_code != 200:
            print("MODEL ANALYTICS TEST FAILED.")
            return

        model = model_data["model"]

        print("\nMODEL AVAILABLE:", model["available"])
        print("MODEL ARTIFACT:", model["artifact"])
        print("CONFIDENCE THRESHOLD:", model["confidence_threshold"])
        print("NUMBER OF CLASSES:", model["number_of_classes"])
        print("MODEL TYPE:", model["pipeline_type"])
        print("ESTIMATOR TYPE:", model["estimator_type"])

        if not model["available"]:
            print("\nWARNING: The model artifact could not be loaded.")
            return

        assert model["number_of_classes"] is not None

        print("\n" + "=" * 60)
        print("REAL ANALYTICS API TEST: SUCCESS")
        print("=" * 60)


if __name__ == "__main__":
    main()
