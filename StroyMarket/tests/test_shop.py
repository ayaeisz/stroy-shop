"""Run from project root: python -m pytest -q (requires pytest and httpx)."""
import os
import tempfile
from pathlib import Path

def test_shop():
    with tempfile.TemporaryDirectory() as folder:
        os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(folder) / 'test.db')
        os.environ['JWT_SECRET'] = 'test-secret-key-only-not-for-deployment'
        from fastapi.testclient import TestClient
        from app.main import app
        from app.database import engine

        with TestClient(app) as c:
            for url in ['/', '/catalog', '/product/1', '/login', '/register', '/docs', '/redoc']:
                assert c.get(url).status_code == 200
            assert c.get('/api/products?q=ЦЕМЕНТ').json()['total'] == 1
            assert c.get('/api/products?min_price=500&max_price=100').status_code == 422
            assert c.get('/api/products?page=2').json()['page'] == 2
            assert c.post('/api/auth/register', json={'name':'Тест','email':'test@example.com','password':'Test12345'}).status_code == 201
            assert c.post('/api/auth/token', data={'username':'test@example.com','password':'Test12345'}).status_code == 200
            assert c.get('/admin').status_code == 403
            assert c.get('/admin/orders').status_code == 403
            assert c.get('/api/orders/admin').status_code == 403
            assert c.post('/api/categories', json={'name':'Тест'}).status_code == 403
            r = c.post('/api/cart', json={'product_id':1,'quantity':2})
            assert r.status_code == 201
            item_id = r.json()['id']
            assert c.put(f'/api/cart/{item_id}', json={'quantity':3}).status_code == 200
            assert c.put(f'/api/cart/{item_id}', json={'quantity':0}).status_code == 422
            order = c.post('/api/orders', json={'recipient':'Тест','phone':'+77001234567','address':'Кокшетау, дом 1'})
            assert order.status_code == 201 and order.json()['total'] == 9450
            assert c.get('/api/products/1').json()['stock'] == 177
            assert c.get('/api/cart').json() == []
            assert len(c.get('/api/orders').json()) == 1
            assert c.post('/api/auth/logout').status_code == 200
            assert c.get('/api/orders').status_code == 401
            assert c.get('/api/orders/admin').status_code == 401
            assert c.get('/admin/orders', follow_redirects=False).status_code == 303
            assert c.post('/api/auth/register', json={'name':'Второй покупатель','email':'second@example.com','password':'Test12345'}).status_code == 201
            assert c.post('/api/auth/token', data={'username':'second@example.com','password':'Test12345'}).status_code == 200
            assert c.get('/api/orders').json() == []
            assert c.post('/api/cart', json={'product_id':2,'quantity':1}).status_code == 201
            second = c.post('/api/orders', json={'recipient':'Другой получатель','phone':'+77007654321','address':'Астана, дом 2'})
            assert second.status_code == 201
            assert [o['id'] for o in c.get('/api/orders').json()] == [second.json()['id']]
            assert c.get('/api/orders/admin').status_code == 403
            assert c.get('/admin/orders').status_code == 403
            assert c.post('/api/auth/logout').status_code == 200
            assert c.post('/api/auth/token', data={'username':'admin@stroy.local','password':'Admin12345!'}).status_code == 200
            assert c.get('/admin').status_code == 200
            assert '/admin/orders' in c.get('/admin').text
            assert c.get('/api/orders').json() == []
            all_orders = c.get('/api/orders/admin')
            assert all_orders.status_code == 200
            assert all_orders.headers['cache-control'] == 'no-store'
            records = all_orders.json()
            assert [o['id'] for o in records] == [second.json()['id'], order.json()['id']]
            assert records[0]['user']['email'] == 'second@example.com'
            assert records[0]['recipient'] == 'Другой получатель'
            assert records[1]['user']['email'] == 'test@example.com'
            assert records[1]['total'] == 9450 and records[1]['items'][0]['quantity'] == 3
            assert 'password_hash' not in records[1]['user']
            html = c.get('/admin/orders')
            assert html.status_code == 200 and html.headers['cache-control'] == 'no-store'
            for value in ['test@example.com', 'second@example.com', 'Другой получатель', '9 450', 'Кокшетау, дом 1', 'Цемент', 'Заказы покупателей']:
                assert value in html.text
            cid = c.post('/api/categories', json={'name':'Новая категория'}).json()['id']
            data = {'name':'Тест товар','description':'Описание теста','price':400,'stock':5,'unit':'шт.','category_id':cid}
            p = c.post('/api/products', json=data)
            assert p.status_code == 201
            pid = p.json()['id']
            assert c.put(f'/api/products/{pid}', json={**data,'price':600}).json()['price'] == 600
            assert c.delete(f'/api/categories/{cid}').status_code == 409
            assert c.delete(f'/api/products/{pid}').status_code == 204
            assert c.put(f'/api/categories/{cid}', json={'name':'Другая категория'}).status_code == 200
            assert c.delete(f'/api/categories/{cid}').status_code == 204
            # Password changes: administrator and buyer, validation and session revocation.
            endpoint = '/api/auth/change-password'
            assert 'password-form' in c.get('/account').text
            assert c.get('/account').headers['cache-control'] == 'no-store'
            admin_old = c.cookies['access_token']
            admin_change = {'current_password':'Admin12345!', 'new_password':'AdminNew123!', 'confirm_password':'AdminNew123!'}
            assert c.post(endpoint, json=admin_change).status_code == 200
            assert 'access_token' not in c.cookies
            assert c.get('/api/orders/admin', headers={'Authorization':'Bearer '+admin_old}).status_code == 401
            assert c.post('/api/auth/token', data={'username':'admin@stroy.local','password':'Admin12345!'}).status_code == 401
            assert c.post('/api/auth/token', data={'username':'admin@stroy.local','password':'AdminNew123!'}).status_code == 200
            assert len(c.get('/api/orders/admin').json()) == 2
            assert c.post('/api/auth/logout').status_code == 200
            assert 'Пароль успешно изменён' in c.get('/login?password_changed=1').text
            change = {'current_password':'Test12345', 'new_password':'BuyerNew123!', 'confirm_password':'BuyerNew123!'}
            assert c.post(endpoint, json=change).status_code == 401
            assert c.post('/api/auth/token', data={'username':'test@example.com','password':'Test12345'}).status_code == 200
            buyer_old = c.cookies['access_token']
            assert c.post(endpoint, json={**change,'current_password':'Wrong12345'}).status_code == 400
            assert c.post(endpoint, json={**change,'confirm_password':'Other12345'}).status_code == 422
            assert c.post(endpoint, json={**change,'new_password':'short','confirm_password':'short'}).status_code == 422
            assert c.post(endpoint, json={**change,'new_password':'я'*37,'confirm_password':'я'*37}).status_code == 422
            assert c.post(endpoint, json={**change,'new_password':'Test12345','confirm_password':'Test12345'}).status_code == 422
            assert c.post(endpoint, json={**change,'user_id':1}).status_code == 422
            assert c.get('/api/auth/me').status_code == 200
            assert c.post(endpoint, json=change).status_code == 200
            assert c.get('/api/auth/me', headers={'Authorization':'Bearer '+buyer_old}).status_code == 401
            assert c.post('/api/auth/token', data={'username':'test@example.com','password':'Test12345'}).status_code == 401
            assert c.post('/api/auth/token', data={'username':'test@example.com','password':'BuyerNew123!'}).status_code == 200
            assert [o['id'] for o in c.get('/api/orders').json()] == [order.json()['id']]
            assert c.get('/api/orders/admin').status_code == 403
            assert c.post('/api/auth/logout').status_code == 200
            assert c.post('/api/auth/token', data={'username':'second@example.com','password':'Test12345'}).status_code == 200
            assert [o['id'] for o in c.get('/api/orders').json()] == [second.json()['id']]
            from app.database import Session
            from app.models import User
            from app.security import verify_password
            from sqlalchemy import select
            with Session() as db:
                buyer = db.scalar(select(User).where(User.email == 'test@example.com'))
                assert buyer.password_hash != 'BuyerNew123!'
                assert verify_password('BuyerNew123!', buyer.password_hash)
        # Restarting must not restore the original administrator password.
        with TestClient(app) as c:
            assert c.post('/api/auth/token', data={'username':'admin@stroy.local','password':'Admin12345!'}).status_code == 401
            assert c.post('/api/auth/token', data={'username':'admin@stroy.local','password':'AdminNew123!'}).status_code == 200
        engine.dispose()
