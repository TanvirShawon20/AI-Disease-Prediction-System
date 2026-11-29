# AI-Powered Disease Prediction and Health Recommendation System

An educational machine-learning project that predicts a disease class from a user-submitted symptom set and provides supporting application features such as JWT authentication, personal prediction history, feedback, disease information, analytics, PDF reports, and interactive API documentation.

> **Important medical disclaimer:** This project is an educational decision-support prototype, not a medical device and not a substitute for a qualified healthcare professional. A model prediction is not a diagnosis. Users must not start, stop, or change treatment based on this application. Sudden or severe symptoms require appropriate urgent medical care.

## Features

- Symptom-based prediction using the saved scikit-learn pipeline.
- Prediction confidence, confidence-threshold flag, and top-three class probabilities.
- Traditional Flask website registration, login, logout, and dashboard.
- Versioned REST API (`/api/v1`) with JWT access-token authentication.
- User-specific prediction history with pagination and ownership checks.
- Prediction feedback with rating validation and ownership checks.
- Disease information list, search, and detail endpoints.
- Per-user analytics summary, daily trends, and model metadata.
- In-memory PDF prediction reports with ownership checks.
- Swagger UI and a JSON API specification.
- Automated tests using an isolated in-memory SQLite database.

## Technology stack

- **Backend:** Python, Flask, Flask-RESTX
- **Authentication:** Flask-Login for the website; Flask-JWT-Extended for API v1
- **Database:** Flask-SQLAlchemy, SQLite for development, PostgreSQL support for production
- **Migrations:** Flask-Migrate / Alembic
- **Machine learning:** pandas, NumPy, scikit-learn, joblib, imbalanced-learn, SHAP
- **Caching:** Flask-Caching (`SimpleCache` in the current configuration)
- **PDF:** ReportLab
- **Testing:** pytest
- **Research and notebooks:** Jupyter, matplotlib, seaborn, ydata-profiling and related packages

## Machine-learning model

The current saved model is a scikit-learn `Pipeline` whose final estimator is a `KNeighborsClassifier`. The trained model reports **41 disease classes**. The prediction module uses a confidence threshold of **0.60** to set its `is_confident` flag and returns up to three ranked class probabilities.

A confidence/probability is not model accuracy and must not be interpreted as clinical certainty. The original class labels are part of the model interface. Preserve their exact spelling, capitalization, and whitespace when matching labels to disease information records.

The model artifact is expected at:

```text
models/disease_prediction_model.pkl
```

Model files (`*.pkl`) are excluded from Git by the current `.gitignore`. Obtain or generate the artifact through the project's approved training workflow; do not assume it is present after cloning.

## Project structure

```text
AI_Disease_Prediction/
├── app/
│   ├── api/                 # Legacy session-authenticated API
│   ├── api_v1/              # JWT-protected and public versioned endpoints
│   ├── auth/                # Website authentication
│   ├── documentation/       # Swagger UI / API specification
│   ├── ml/                  # Predictor and explainability modules
│   ├── models/              # SQLAlchemy models
│   ├── services/            # Analytics and PDF services
│   ├── statics/
│   └── templates/
├── data/
│   ├── raw/                 # Local source data; excluded from Git
│   ├── processed/
│   └── seed/                # Curated disease information seed data
├── migrations/
├── models/                  # Local trained model artifact; *.pkl ignored
├── notebooks/
├── scripts/                 # Local verification and maintenance scripts
├── tests/
├── config.py
├── requirements.txt
├── run.py
└── README.md
```

## Setup on Windows (PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/TanvirShawon20/AI-Disease-Prediction-System.git
cd AI-Disease-Prediction-System
```

### 2. Create and activate the virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

### 3. Install dependencies

For local development, install both production and development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

For production deployment, install only application dependencies:

```bash
pip install -r requirements.txt
```

The `requirements.txt` file contains application runtime dependencies, including Flask, database connectivity, machine learning, model explainability, and PDF generation.

The `requirements-dev.txt` file includes all production dependencies plus pytest, Jupyter, and data analysis and visualization tools.
### 4. Configure environment variables

Copy the example file and replace both placeholders with independently generated secrets:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48)); print('JWT_SECRET_KEY=' + secrets.token_urlsafe(48))"
```

Put the generated values into `.env`:

```env
SECRET_KEY=your-generated-secret
JWT_SECRET_KEY=a-different-generated-secret
```

Do not commit `.env`, share its values, or reuse the example placeholders in production. The development configuration uses the local SQLite database. Production requires a strong `SECRET_KEY`, a different strong `JWT_SECRET_KEY`, and `DATABASE_URL` configured in the deployment platform's environment settings.

### 5. Provide the trained model artifact

Place the trained artifact at:

```text
models/disease_prediction_model.pkl
```

The prediction and model-analytics endpoints need this file. Keep it out of Git unless you have explicitly decided that storing the artifact in the repository is appropriate.

### 6. Apply database migrations

```powershell
flask --app run db upgrade
```

For a normal fresh checkout, use the migration history committed in `migrations/`. Do not run `db stamp base` as a routine setup command; it changes migration tracking and is not a substitute for applying migrations.

### 7. Start the development server

```powershell
flask --app run run --debug
```

Open:

- Website: `http://127.0.0.1:5000/`
- Swagger UI: `http://127.0.0.1:5000/api/docs`
- Swagger JSON: `http://127.0.0.1:5000/api/swagger.json`
- Health check: `http://127.0.0.1:5000/health`

## API endpoint reference

The Swagger UI at `/api/docs` is the interactive reference. The main endpoints currently implemented are:

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/api/status` | Public | Legacy API status |
| POST | `/api/predict` | Website session | Legacy prediction endpoint |
| GET | `/api/history` | Website session | Legacy prediction history |
| POST | `/api/v1/auth/register` | Public | Register an API user |
| POST | `/api/v1/auth/login` | Public | Obtain a JWT access token |
| GET | `/api/v1/auth/me` | JWT | Current user profile |
| POST | `/api/v1/predict` | JWT | Run disease prediction and save history |
| GET | `/api/v1/history` | JWT | Paginated personal history |
| GET | `/api/v1/history/<prediction_id>` | JWT | Retrieve an owned prediction |
| POST | `/api/v1/feedback/<prediction_id>` | JWT | Submit feedback for an owned prediction |
| GET | `/api/v1/diseases` | Public | Paginated disease catalogue |
| GET | `/api/v1/diseases/search?q=...` | Public | Search disease information |
| GET | `/api/v1/diseases/<disease_id>` | Public | Retrieve one disease record |
| GET | `/api/v1/analytics/summary` | JWT | Personal prediction and feedback summary |
| GET | `/api/v1/analytics/trends?days=7` | JWT | Personal prediction trends (7, 30, or 90 days) |
| GET | `/api/v1/analytics/models` | JWT | Model artifact metadata |
| GET | `/api/v1/report/<prediction_id>/pdf` | JWT | Download an owned prediction report |

For protected API v1 endpoints, send the access token in the HTTP header:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Disease information endpoints are public and read-only. Prediction history, feedback, analytics, and PDF report endpoints are scoped to the authenticated user.

## Disease information catalogue

The disease prediction model contains 41 original class labels. A curated seed file is provided at:

```text
data/seed/disease_info_seed.json
```

The corresponding seed script is:

```text
scripts/seed_disease_info.py
```

The script defaults to **dry-run mode**. It checks that the JSON names match the model's 41 class labels exactly, including whitespace and spelling, then previews inserts and updates without changing the database:

```powershell
python scripts/seed_disease_info.py
```

Review the descriptions, precautions, and source URLs before writing them. To apply the reviewed records to the development database:

```powershell
python scripts/seed_disease_info.py --apply
```

The script performs an idempotent insert/update by exact disease name. It does not delete unrelated disease records. The catalogue text is brief educational information, not individualized medical advice or a clinical guideline. Review source material and update entries as authoritative guidance changes.

## Testing

Run the complete test suite from the project root:

```powershell
python -m pytest -q
```

The test fixture uses the `testing` configuration and an in-memory SQLite database. It must not use or delete the development database in `instance/`.

Check installed dependencies:

```powershell
python -m pip check
```

Useful manual integration scripts are located in `scripts/`, including prediction, feedback, analytics, and PDF report smoke tests. These scripts can use the development database and create records, so review their prompts and effects before running them.

## Security and deployment notes

- Never commit `.env`, local SQLite databases, model artifacts, raw private data, or generated personal PDF reports.
- Use independent, strong Flask and JWT secrets in production.
- Serve production traffic through a production WSGI server and HTTPS; the Flask development server is for local development only.
- Configure PostgreSQL through `DATABASE_URL` and the `psycopg` driver for production.
- The current `SimpleCache` is process-local. Use a shared cache such as Redis if the production deployment runs multiple workers or instances.
- Review authorization, rate limiting, logging, backup, and monitoring settings before public deployment.
- Treat symptom data and generated prediction reports as sensitive user information.

## Limitations

- This project is an academic/educational prototype. Its predictions are not a diagnosis, and confidence scores do not establish clinical accuracy.
- The disease information table must be populated with the reviewed seed data before the catalogue endpoints return records.
- The model artifact and raw dataset are not included by the current Git ignore rules.
- No claim of clinical validation, regulatory approval, or production medical suitability is made.

## License and data attribution

Add the applicable license and dataset attribution after confirming the license terms of the source dataset, model artifacts, and any third-party materials used by the project.
