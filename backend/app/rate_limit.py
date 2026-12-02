import time
from functools import lru_cache
from fastapi import HTTPException
from sqlalchemy import case,create_engine
from sqlalchemy.dialects.postgresql import insert
from .db import RateBucket


@lru_cache(maxsize=8)
def limiter_engine(url):
    return create_engine(url,pool_size=2,max_overflow=2,pool_timeout=5,pool_pre_ping=True)


def check_rate_limit(bind,user_id,heavy=False):
    if bind.dialect.name!='postgresql': return
    window=int(time.time())//60
    limit=20 if heavy else 180
    key=f'{user_id}:{"heavy" if heavy else "general"}'
    # Separate small pool avoids nested-connection deadlocks under concurrent requests.
    engine=limiter_engine(bind.url.render_as_string(hide_password=False))
    with engine.begin() as connection:
        statement=insert(RateBucket).values(key=key,count=1,window=window).on_conflict_do_update(index_elements=[RateBucket.key],set_={'count':case((RateBucket.window==window,RateBucket.count+1),else_=1),'window':window}).returning(RateBucket.count)
        count=connection.execute(statement).scalar_one()
    if count>limit: raise HTTPException(429,'Request limit reached. Try again in the next minute.',headers={'Retry-After':'60'})
