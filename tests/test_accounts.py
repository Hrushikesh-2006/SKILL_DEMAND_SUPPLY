import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.auth import Credentials, provision


class Accounts(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, AUTH_DB_PATH=folder+'/a.sqlite3'):
            api = TestClient(app, base_url="http://testserver/api/auth/")
            student = dict(email='student@example.org', password='test-password-1')
            admin = dict(student,email='admin@example.org')
            def login(data):
                return {'Authorization':'Bearer '+api.post('login',json=data).json()['token']}
            self.assertEqual(api.get('accounts').status_code,401)
            self.assertEqual(api.post('register',json=dict(student,role='admin')).status_code,422)
            self.assertEqual(api.post('register',json=student).status_code,201)
            self.assertEqual(api.post('register',json=student).status_code,409)
            self.assertEqual(api.post('login',json=dict(student,password='invalid-password')).status_code,401)
            user = login(student)
            self.assertEqual(api.get('accounts',headers=user).status_code,403)
            self.assertEqual(api.get('plans/institution',headers=user).status_code,403)
            provision(Credentials(**admin))
            with self.assertRaises(ValueError):
                provision(Credentials(**student))
            root = login(admin)
            self.assertEqual(len(api.get('accounts',headers=root).json()),2)
            for token,uid,role,status in [(user,1,'admin',403),(root,2,'student',400),(root,1,'bad',400),(root,1,'institution',200)]:
                self.assertEqual(api.patch(f'accounts/{uid}',headers=token,json={'role':role}).status_code,status)
            self.assertEqual(api.get('me',headers=user).status_code,401)
            self.assertEqual(api.get('me',headers=login(student)).json()['role'],'institution')
            teacher=login(student)
            self.assertEqual(api.put('plans/government',headers=teacher,json={'note':'x'}).status_code,403)
            self.assertEqual(api.put('plans/institution',headers=teacher,json={'note':'private'}).status_code,200)
            self.assertEqual(api.get('plans/institution',headers=teacher).json()['note'],'private')
            self.assertEqual(api.get('plans/institution',headers=root).json()['note'],'')
            self.assertEqual(api.post('logout',headers=root).status_code,200)
            self.assertEqual(api.get('me',headers=root).status_code,401)
