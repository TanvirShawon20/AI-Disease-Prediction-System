from datetime import datetime, timedelta, timezone

from flask import current_app
from sqlalchemy import func, select

from app.extensions import db, cache
from app.models import PredictionHistory, PredictionFeedback
from app.ml.predictor import (
    MODEL_PATH,
    CONFIDENCE_THRESHOLD,
    load_model
)


CACHE_TIMEOUT = 300


# ============================================================
# CACHE MANAGEMENT
# ============================================================

def invalidate_user_analytics_cache(user_id):
    """
    Remove cached analytics for one user.

    Called after a new prediction or feedback submission.
    """

    cache_keys = [
        f"analytics:v1:summary:{user_id}",
        f"analytics:v1:models:{user_id}",
    ]

    for days in (7, 30, 90):
        cache_keys.append(
            f"analytics:v1:trends:{user_id}:{days}"
        )

    try:
        for key in cache_keys:
            cache.delete(key)

    except Exception:
        # Analytics cache failure must not break a
        # successfully saved prediction or feedback.
        current_app.logger.exception(
            "Unable to invalidate analytics cache for user %s",
            user_id
        )


# ============================================================
# ANALYTICS SUMMARY
# ============================================================

def get_analytics_summary(user_id):
    """
    Calculate overall analytics for one authenticated user.
    """

    cache_key = f"analytics:v1:summary:{user_id}"

    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    # --------------------------------------------------------
    # 1. Total predictions
    # --------------------------------------------------------

    total_predictions = db.session.scalar(
        select(func.count(PredictionHistory.id)).where(
            PredictionHistory.user_id == user_id
        )
    ) or 0

    # --------------------------------------------------------
    # 2. Average prediction confidence
    # --------------------------------------------------------

    average_confidence = db.session.scalar(
        select(func.avg(PredictionHistory.confidence)).where(
            PredictionHistory.user_id == user_id
        )
    )

    # --------------------------------------------------------
    # 3. Most frequently predicted diseases
    # --------------------------------------------------------

    disease_rows = db.session.execute(
        select(
            PredictionHistory.predicted_disease,
            func.count(PredictionHistory.id).label(
                "prediction_count"
            )
        )
        .where(
            PredictionHistory.user_id == user_id
        )
        .group_by(
            PredictionHistory.predicted_disease
        )
        .order_by(
            func.count(PredictionHistory.id).desc(),
            PredictionHistory.predicted_disease.asc()
        )
        .limit(5)
    ).all()

    top_diseases = [
        {
            "disease": row.predicted_disease,
            "count": int(row.prediction_count)
        }
        for row in disease_rows
    ]

    # --------------------------------------------------------
    # 4. Total feedback submissions
    # --------------------------------------------------------

    total_feedback = db.session.scalar(
        select(func.count(PredictionFeedback.id)).where(
            PredictionFeedback.user_id == user_id
        )
    ) or 0

    # --------------------------------------------------------
    # 5. Average feedback rating
    # --------------------------------------------------------

    average_rating = db.session.scalar(
        select(func.avg(PredictionFeedback.rating)).where(
            PredictionFeedback.user_id == user_id,
            PredictionFeedback.rating.is_not(None)
        )
    )

    # --------------------------------------------------------
    # 6. Build response
    # --------------------------------------------------------

    result = {
        "total_predictions": int(total_predictions),

        "average_confidence": (
            round(float(average_confidence), 4)
            if average_confidence is not None
            else None
        ),

        "top_diseases": top_diseases,

        "total_feedback": int(total_feedback),

        "average_rating": (
            round(float(average_rating), 2)
            if average_rating is not None
            else None
        )
    }

    cache.set(
        cache_key,
        result,
        timeout=CACHE_TIMEOUT
    )

    return result


# ============================================================
# PREDICTION TRENDS
# ============================================================

def get_prediction_trends(user_id, days=30):
    """
    Calculate daily prediction counts and average confidence.

    Dates are interpreted in UTC.
    """

    cache_key = f"analytics:v1:trends:{user_id}:{days}"

    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    # --------------------------------------------------------
    # 1. Calculate date range
    # --------------------------------------------------------

    today = datetime.now(timezone.utc).date()

    start_date = today - timedelta(days=days - 1)

    start_datetime = datetime.combine(
        start_date,
        datetime.min.time(),
        tzinfo=timezone.utc
    )

    end_datetime = datetime.combine(
        today + timedelta(days=1),
        datetime.min.time(),
        tzinfo=timezone.utc
    )

    # --------------------------------------------------------
    # 2. Group predictions by date
    # --------------------------------------------------------

    date_expression = func.date(
        PredictionHistory.created_at
    )

    rows = db.session.execute(
        select(
            date_expression.label("prediction_day"),
            func.count(
                PredictionHistory.id
            ).label("prediction_count"),
            func.avg(
                PredictionHistory.confidence
            ).label("average_confidence")
        )
        .where(
            PredictionHistory.user_id == user_id,
            PredictionHistory.created_at >= start_datetime,
            PredictionHistory.created_at < end_datetime
        )
        .group_by(date_expression)
        .order_by(date_expression)
    ).all()

    # --------------------------------------------------------
    # 3. Convert database results into a date dictionary
    # --------------------------------------------------------

    daily_data = {
        str(row.prediction_day): row
        for row in rows
    }

    # --------------------------------------------------------
    # 4. Include dates with zero predictions
    # --------------------------------------------------------

    items = []

    for offset in range(days):

        current_date = start_date + timedelta(days=offset)

        date_key = current_date.isoformat()

        record = daily_data.get(date_key)

        if record is None:

            items.append({
                "date": date_key,
                "prediction_count": 0,
                "average_confidence": None
            })

        else:

            items.append({
                "date": date_key,

                "prediction_count": int(
                    record.prediction_count
                ),

                "average_confidence": (
                    round(
                        float(record.average_confidence),
                        4
                    )
                    if record.average_confidence is not None
                    else None
                )
            })

    # --------------------------------------------------------
    # 5. Build trends response
    # --------------------------------------------------------

    total_predictions = sum(
        item["prediction_count"]
        for item in items
    )

    result = {
        "days": days,
        "start_date": start_date.isoformat(),
        "end_date": today.isoformat(),
        "total_predictions": total_predictions,
        "items": items
    }

    cache.set(
        cache_key,
        result,
        timeout=CACHE_TIMEOUT
    )

    return result


# ============================================================
# MODEL INFORMATION
# ============================================================

def get_model_analytics(user_id):
    """
    Return current model metadata and the user's
    recorded model versions.
    """

    cache_key = f"analytics:v1:models:{user_id}"

    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    # --------------------------------------------------------
    # 1. Retrieve model versions from prediction history
    # --------------------------------------------------------

    versions = db.session.scalars(
        select(
            PredictionHistory.model_version
        )
        .where(
            PredictionHistory.user_id == user_id,
            PredictionHistory.model_version.is_not(None)
        )
        .distinct()
        .order_by(
            PredictionHistory.model_version
        )
    ).all()

    # --------------------------------------------------------
    # 2. Check model artifact availability
    # --------------------------------------------------------

    model_available = MODEL_PATH.is_file()

    pipeline_type = None
    estimator_type = None
    number_of_classes = None

    model_error = None

    if model_available:

        try:

            model = load_model()

            pipeline_type = type(model).__name__

            estimator = model.named_steps.get("model")

            if estimator is not None:

                estimator_type = type(estimator).__name__

                classes = getattr(
                    estimator,
                    "classes_",
                    None
                )

                if classes is not None:
                    number_of_classes = int(len(classes))

        except Exception:

            current_app.logger.exception(
                "Unable to load model for analytics."
            )

            model_available = False

            model_error = (
                "The trained model could not be loaded."
            )

    else:

        model_error = (
            "The trained model file is not available."
        )

    # --------------------------------------------------------
    # 3. Build model information response
    # --------------------------------------------------------

    result = {
        "available": model_available,

        "artifact": MODEL_PATH.name,

        "confidence_threshold": CONFIDENCE_THRESHOLD,

        "number_of_classes": number_of_classes,

        "pipeline_type": pipeline_type,

        "estimator_type": estimator_type,

        "recorded_model_versions": list(versions),

        "message": model_error
    }

    cache.set(
        cache_key,
        result,
        timeout=CACHE_TIMEOUT
    )

    return result
