# DevTrack

Minimal Django backend for tracking engineering issues (JSON-file storage).

## Run
    pip install django
    python manage.py runserver

## Endpoints (Postman)
| Method | URL | Purpose |
|---|---|---|
| POST | /api/reporters/ | create reporter |
| GET | /api/reporters/ | all reporters |
| GET | /api/reporters/?id=1 | one reporter |
| POST | /api/issues/ | create issue (response includes `message` from describe()) |
| GET | /api/issues/ | all issues |
| GET | /api/issues/?id=1 | one issue |
| GET | /api/issues/?status=open | filter by status |

Run tests: `python manage.py test`
