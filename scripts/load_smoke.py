from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from pathlib import Path
import json,statistics
import httpx

base='http://127.0.0.1:8001'
sessions=[httpx.get(base+'/__browser_fixture/session?role=platform_user',timeout=10).json() for _ in range(10)]
def worker(index):
    times=[];statuses=[]
    with httpx.Client(base_url=base,headers={'Authorization':'Bearer '+sessions[index]['access_token']},timeout=15) as client:
        for number in range(5):
            start=perf_counter();created=client.post('/v1/projects',json={'name':f'Operational load fixture {index}-{number}'});times.append(perf_counter()-start);statuses.append(created.status_code)
            if created.status_code!=201:continue
            identifier=created.json()['id']
            for method,path,body in [('GET','/v1/projects/'+identifier,None),('PUT','/v1/projects/'+identifier,{'name':f'Operational load fixture {index}-{number} revised'}),('DELETE','/v1/projects/'+identifier,None)]:
                start=perf_counter();response=client.request(method,path,json=body);times.append(perf_counter()-start);statuses.append(response.status_code)
    return times,statuses
start=perf_counter()
with ThreadPoolExecutor(max_workers=10) as pool: samples=list(pool.map(worker,range(10)))
times=sorted(value for sample,_ in samples for value in sample);statuses=[status for _,sample in samples for status in sample]
report={'purpose':'Operational CRUD smoke test; not a scientific engine benchmark','environment':'Local Windows; PostgreSQL 16.16; FastAPI; loopback HTTP; controlled test-provider transport; production Supabase network excluded',
        'concurrent_sessions':10,'cycles_per_session':5,'requests':len(times),'errors':sum(status not in (200,201,204) for status in statuses),
        'p50_seconds':round(statistics.median(times),4),'p95_seconds':round(times[int(.95*(len(times)-1))],4),'maximum_seconds':round(max(times),4),'elapsed_seconds':round(perf_counter()-start,2),
        'scientific_engine_invocations':0,'participant_responses_collected':0}
Path('load-smoke-result.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
assert report['requests']==200 and report['errors']==0
assert report['p95_seconds']<=2,'Proposed local CRUD p95 target was not met'
