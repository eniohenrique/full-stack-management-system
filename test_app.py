import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import make_app, add_user


class DeskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'test.db'
        self.client = TestClient(make_app(path))
        add_user(path, 'admin', 'test-only-password-1', 'admin')
        add_user(path, 'viewer', 'test-only-password-2', 'viewer')

    def auth(self, name='admin'):
        result = self.client.post('/api/login', json={'username': name, 'password': 'test-only-password-' + ('1' if name=='admin' else '2')})
        self.assertEqual(result.status_code, 200)
        return {'Authorization': 'Bearer ' + result.json()['token']}

    def test_no_credentials(self):
        self.assertEqual(self.client.get('/api/tickets').status_code, 401)

    def test_admin_lifecycle(self):
        headers = self.auth()
        res = self.client.post('/api/tickets', headers=headers, json={'title':'Teste integração','priority':'high'})
        self.assertEqual(res.status_code, 201)
        tid = res.json()['id']
        self.assertEqual(self.client.patch(f'/api/tickets/{tid}', headers=headers, json={'status':'closed'}).json()['status'], 'closed')
        self.assertEqual(len(self.client.get('/api/tickets',headers=headers).json()),1)
        self.assertEqual(self.client.delete(f'/api/tickets/{tid}',headers=headers).status_code,200)
        self.assertEqual(self.client.get('/api/tickets',headers=headers).json(), [])

    def test_viewer_forbidden(self):
        headers = self.auth('viewer')
        self.assertEqual(self.client.get('/api/tickets',headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/tickets',headers=headers,json={'title':'teste','priority':'low'}).status_code,403)
        self.assertEqual(self.client.patch('/api/tickets/1',headers=headers,json={'status':'closed'}).status_code,403)
        self.assertEqual(self.client.delete('/api/tickets/1',headers=headers).status_code,403)

    def test_invalid_and_logout(self):
        self.assertEqual(self.client.post('/api/login',json={'username':'admin','password':'incorrect'}).status_code,401)
        headers=self.auth()
        self.assertEqual(self.client.post('/api/tickets',headers=headers,json={'title':'x','priority':'unknown'}).status_code,422)
        self.assertEqual(self.client.post('/api/logout',headers=headers).status_code,200)
        self.assertEqual(self.client.get('/api/me',headers=headers).status_code,401)

    def test_frontend(self):
        self.assertIn('Service Desk',self.client.get('/').text)
        self.assertEqual(self.client.get('/app.js').status_code,200)


if __name__ == '__main__':
    unittest.main()
