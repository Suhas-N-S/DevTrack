import json
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import (
    Reporter, Issue, CriticalIssue, LowPriorityIssue, VALID_STATUSES,
)

ISSUES_FILE = Path(settings.BASE_DIR) / 'issues.json'
REPORTERS_FILE = Path(settings.BASE_DIR) / 'reporters.json'


# ---------- JSON file helpers ----------
def read_data(path):
    """Return the list stored in a JSON file (empty list if missing/blank)."""
    if not path.exists():
        return []
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def write_data(path, records):
    with open(path, 'w') as f:
        json.dump(records, f, indent=2)


def error(message, status):
    return JsonResponse({'error': message}, status=status)


def parse_body(request):
    """Parse a JSON object from the request body, or return None if invalid."""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def next_id(records):
    return max((r['id'] for r in records), default=0) + 1


# ---------- Reporters ----------
@csrf_exempt
def reporters(request):
    if request.method == 'POST':
        return create_reporter(request)
    if request.method == 'GET':
        return get_reporters(request)
    return error('Method not allowed', 405)


def create_reporter(request):
    data = parse_body(request)
    if data is None:
        return error('Invalid JSON body', 400)

    records = read_data(REPORTERS_FILE)
    reporter_id = data.get('id', next_id(records))

    reporter = Reporter(
        id=reporter_id,
        name=data.get('name'),
        email=data.get('email'),
        team=data.get('team'),
    )
    try:
        reporter.validate()
    except ValueError as e:
        return error(str(e), 400)

    if any(r['id'] == reporter.id for r in records):
        return error('Reporter with this ID already exists', 400)

    records.append(reporter.to_dict())
    write_data(REPORTERS_FILE, records)
    return JsonResponse(reporter.to_dict(), status=201)


def get_reporters(request):
    records = read_data(REPORTERS_FILE)
    reporter_id = request.GET.get('id')
    if reporter_id is None:
        return JsonResponse(records, safe=False, status=200)

    try:
        reporter_id = int(reporter_id)
    except ValueError:
        return error('ID must be an integer', 400)

    for record in records:
        if record['id'] == reporter_id:
            return JsonResponse(record, status=200)
    return error('Reporter not found', 404)


# ---------- Issues ----------
@csrf_exempt
def issues(request):
    if request.method == 'POST':
        return create_issue(request)
    if request.method == 'GET':
        return get_issues(request)
    return error('Method not allowed', 405)


def create_issue(request):
    data = parse_body(request)
    if data is None:
        return error('Invalid JSON body', 400)

    records = read_data(ISSUES_FILE)
    fields = dict(
        id=data.get('id', next_id(records)),
        title=data.get('title'),
        description=data.get('description', ''),
        status=data.get('status', 'open'),
        priority=data.get('priority'),
        reporter_id=data.get('reporter_id'),
    )

    # Pick the correct subclass based on priority
    if fields['priority'] == 'critical':
        issue = CriticalIssue(**fields)
    elif fields['priority'] == 'low':
        issue = LowPriorityIssue(**fields)
    else:
        issue = Issue(**fields)

    try:
        issue.validate()
    except ValueError as e:
        return error(str(e), 400)

    if any(r['id'] == issue.id for r in records):
        return error('Issue with this ID already exists', 400)

    records.append(issue.to_dict())
    write_data(ISSUES_FILE, records)

    response_data = issue.to_dict()
    response_data['message'] = issue.describe()
    return JsonResponse(response_data, status=201)


def get_issues(request):
    records = read_data(ISSUES_FILE)

    issue_id = request.GET.get('id')
    if issue_id is not None:
        try:
            issue_id = int(issue_id)
        except ValueError:
            return error('ID must be an integer', 400)
        for record in records:
            if record['id'] == issue_id:
                return JsonResponse(record, status=200)
        return error('Issue not found', 404)

    status = request.GET.get('status')
    if status is not None:
        if status not in VALID_STATUSES:
            return error(
                f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}", 400)
        records = [r for r in records if r['status'] == status]

    return JsonResponse(records, safe=False, status=200)
