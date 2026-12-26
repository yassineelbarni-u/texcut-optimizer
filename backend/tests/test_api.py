import os
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
from fastapi.testclient import TestClient
from app.main import app
from app.optimization.solver import solve
client = TestClient(app)
example = {'fabric':'Coton','width':150,'unit':'cm','orders':[{'reference':'A','width':60,'quantity':3},{'reference':'B','width':50,'quantity':2},{'reference':'C','width':40,'quantity':4}]}
def test_example():
    r = solve(150,'cm',example['orders'])
    assert (r['rolls'],r['used'],r['waste'],r['utilization'],r['status']) == (3,440,10,97.78,'optimal')
    assert sum(p['repetitions'] * next((x['quantity'] for x in p['pieces'] if x['reference']== 'C'),0) for p in r['plans']) == 4

def test_zero_waste_and_same_width():
    r=solve(100,'cm',[{'reference':'A','width':50,'quantity':1},{'reference':'B','width':50,'quantity':1}])
    assert r['rolls']==1 and r['waste']==0

def test_decimal_and_compare():
    d={'fabric':'T','width':10.5,'orders':[{'reference':'A','width':5.25,'quantity':2}]}
    assert client.post('/api/compare',json=d).json()['ortools']['waste']==0

def test_api_crud_pdf():
    r=client.post('/api/optimizations',json=example)
    assert r.status_code==200
    item=r.json(); i=item['id']
    assert client.get('/api/optimizations').json()[0]['id']==i
    assert client.get(f'/api/optimizations/{i}/pdf').content.startswith(b'%PDF')
    assert client.delete(f'/api/optimizations/{i}').status_code==204
    assert client.get(f'/api/optimizations/{i}').status_code==404

def test_validation():
    for width, quantity in [(-1,1),(40,0),(151,1)]:
        d={**example,'orders':[{'reference':'X','width':width,'quantity':quantity}]}
        assert client.post('/api/optimizations',json=d).status_code==422

def test_rejects_dimensions_beyond_supported_precision():
    for unit, width, order_width in [('cm', 10.001, 5), ('cm', 10, 5.001), ('mm', 10.01, 5), ('mm', 10, 5.01)]:
        data={'fabric':'T','unit':unit,'width':width,'orders':[{'reference':'A','width':order_width,'quantity':1}]}
        assert client.post('/api/optimizations',json=data).status_code==422

def test_large_quantity_and_timeout():
    r=solve(100,'cm',[{'reference':'A','width':30,'quantity':100}], time_limit=0.001)
    assert r['pieces']==100 and r['status'] in ('optimal','réalisable')
    assert sum(p['repetitions']*sum(x['quantity'] for x in p['pieces']) for p in r['plans'])==100
