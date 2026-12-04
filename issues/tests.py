import json
from pathlib import Path
from unittest.mock import patch
import tempfile

from django.test import TestCase

from issues import views


class DevTrackAPITests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p1 = patch.object(views, 'ISSUES_FILE', Path(self.tmp.name) / 'issues.json')
        self.p2 = patch.object(views, 'REPORTERS_FILE', Path(self.tmp.name) / 'reporters.json')
        self.p1.start(); self.p2.start()

    def tearDown(self):
        self.p1.stop(); self.p2.stop(); self.tmp.cleanup()

    def post(self, url, body):
        return self.client.post(url, json.dumps(body), content_type='application/json')

    def test_reporter_flow(self):
        r = self.post('/api/reporters/', {'id': 1, 'name': 'Asha', 'email': 'a@x.com', 'team': 'backend'})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get('/api/reporters/').json()[0]['name'], 'Asha')
        self.assertEqual(self.client.get('/api/reporters/?id=1').json()['team'], 'backend')
        self.assertEqual(self.client.get('/api/reporters/?id=9').status_code, 404)
        bad = self.post('/api/reporters/', {'id': 2, 'name': '', 'email': 'a@x.com', 'team': 'x'})
        self.assertEqual(bad.json(), {'error': 'Name cannot be empty'})
        bad = self.post('/api/reporters/', {'id': 3, 'name': 'B', 'email': 'nope', 'team': 'x'})
        self.assertEqual(bad.json(), {'error': 'Invalid email'})

    def test_issue_flow(self):
        body = {'id': 1, 'title': 'Login button not working on mobile',
                'description': 'Users on iOS 17 cannot tap the login button',
                'status': 'open', 'priority': 'critical', 'reporter_id': 1}
        r = self.post('/api/issues/', body)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['message'],
                         '[URGENT] Login button not working on mobile — needs immediate attention')
        low = self.post('/api/issues/', {**body, 'id': 2, 'title': 'Typo', 'priority': 'low', 'status': 'closed'})
        self.assertIn('low priority, handle when free', low.json()['message'])
        med = self.post('/api/issues/', {**body, 'id': 3, 'title': 'Slow', 'priority': 'medium'})
        self.assertEqual(med.json()['message'], 'Slow [medium]')
        self.assertEqual(len(self.client.get('/api/issues/').json()), 3)
        self.assertEqual(len(self.client.get('/api/issues/?status=open').json()), 2)
        self.assertEqual(self.client.get('/api/issues/?id=2').json()['title'], 'Typo')
        nf = self.client.get('/api/issues/?id=99')
        self.assertEqual((nf.status_code, nf.json()), (404, {'error': 'Issue not found'}))

    def test_issue_validation(self):
        base = {'id': 1, 'title': 'T', 'description': 'd', 'status': 'open', 'priority': 'high', 'reporter_id': 1}
        r = self.post('/api/issues/', {**base, 'title': ''})
        self.assertEqual((r.status_code, r.json()), (400, {'error': 'Title cannot be empty'}))
        self.assertEqual(self.post('/api/issues/', {**base, 'status': 'wip'}).status_code, 400)
        self.assertEqual(self.post('/api/issues/', {**base, 'priority': 'urgent'}).status_code, 400)
        self.post('/api/issues/', base)
        self.assertEqual(self.post('/api/issues/', base).status_code, 400)  # duplicate id
